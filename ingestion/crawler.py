"""
Async BFS web crawler replacing Elastic Open Crawler.
Crawls 5 govt seed URLs, extracts text, writes to ES index 'worker-rights-docs'.

Usage:
    python -m uv run python ingestion/crawler.py
"""
import asyncio
import hashlib
import os
from collections import deque
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from elasticsearch import Elasticsearch, helpers
from rich.console import Console

load_dotenv()

console = Console()

SEED_URLS = [
    "https://labour.karnataka.gov.in/",
    "https://labour.gov.in/",
    "https://www.esic.gov.in/",
    "https://www.epfo.gov.in/",
    "https://bocwwb.karnataka.gov.in/",
]

MAX_DEPTH = 2
MAX_PAGES_PER_DOMAIN = 100
INDEX_NAME = "worker-rights-docs"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; WorkerRightsBot/1.0; "
        "educational research on labour rights)"
    )
}


def get_es_client() -> Elasticsearch:
    cloud_id = os.environ.get("ES_CLOUD_ID")
    api_key = os.environ.get("ES_API_KEY")
    es_url = os.environ.get("ES_URL")

    if cloud_id and api_key:
        return Elasticsearch(cloud_id=cloud_id, api_key=api_key)
    elif es_url:
        return Elasticsearch(es_url)
    else:
        raise ValueError("Set ES_CLOUD_ID + ES_API_KEY or ES_URL in .env")


def doc_id(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()


def extract_text(html: str) -> tuple[str, str]:
    """Returns (title, body_text) stripping nav/footer noise."""
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
        tag.decompose()
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    body = soup.get_text(separator="\n", strip=True)
    return title, body


def extract_links(html: str, base_url: str, seed_netloc: str) -> list[str]:
    """Extract same-domain links from a page."""
    soup = BeautifulSoup(html, "lxml")
    links = []
    for a in soup.find_all("a", href=True):
        href = urljoin(base_url, a["href"]).split("#")[0]
        parsed = urlparse(href)
        if parsed.scheme in ("http", "https") and parsed.netloc == seed_netloc:
            links.append(href)
    return list(set(links))


async def crawl_domain(seed_url: str, client: httpx.AsyncClient) -> list[dict]:
    """BFS crawl a single domain. Returns list of page dicts."""
    seed_netloc = urlparse(seed_url).netloc
    visited: set[str] = set()
    queue: deque[tuple[str, int]] = deque([(seed_url, 0)])
    docs = []

    while queue and len(visited) < MAX_PAGES_PER_DOMAIN:
        url, depth = queue.popleft()
        if url in visited:
            continue
        visited.add(url)

        try:
            resp = await client.get(url, follow_redirects=True, timeout=15.0)
            if resp.status_code != 200:
                continue
            if "html" not in resp.headers.get("content-type", ""):
                continue

            html = resp.text
            title, body = extract_text(html)

            if len(body.strip()) > 150:
                docs.append({
                    "url": str(resp.url),
                    "title": title,
                    "body": body,
                    "source_domain": seed_netloc,
                })
                console.log(f"[green]✓[/green] ({depth}) {url[:80]} — {len(body)} chars")

            if depth < MAX_DEPTH:
                for link in extract_links(html, url, seed_netloc):
                    if link not in visited:
                        queue.append((link, depth + 1))

        except Exception as e:
            console.log(f"[yellow]skip[/yellow] {url[:80]}: {e}")

    return docs


def create_index(es: Elasticsearch) -> None:
    if es.indices.exists(index=INDEX_NAME):
        console.print(f"Index '{INDEX_NAME}' already exists — skipping")
        return
    es.indices.create(
        index=INDEX_NAME,
        body={
            "mappings": {
                "properties": {
                    "url":           {"type": "keyword"},
                    "title":         {"type": "text"},
                    "body":          {"type": "text"},
                    "source_domain": {"type": "keyword"},
                }
            }
        },
    )
    console.print(f"[bold]Created index:[/bold] {INDEX_NAME}")


def bulk_index(es: Elasticsearch, docs: list[dict]) -> None:
    actions = [
        {"_index": INDEX_NAME, "_id": doc_id(d["url"]), "_source": d}
        for d in docs
    ]
    helpers.bulk(es, actions)
    console.print(f"  → Indexed [bold]{len(actions)}[/bold] documents")


async def run() -> None:
    es = get_es_client()
    create_index(es)

    async with httpx.AsyncClient(headers=HEADERS) as client:
        for seed in SEED_URLS:
            console.rule(f"[bold blue]{seed}[/bold blue]")
            docs = await crawl_domain(seed, client)
            if docs:
                bulk_index(es, docs)
            console.print(f"  [bold]{seed}[/bold]: {len(docs)} pages\n")

    total = es.count(index=INDEX_NAME)["count"]
    console.print(f"\n[bold green]Crawl complete. '{INDEX_NAME}' has {total} documents.[/bold green]")


if __name__ == "__main__":
    asyncio.run(run())
