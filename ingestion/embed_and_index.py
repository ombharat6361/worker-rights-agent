"""
Reads crawled docs from worker-rights-docs, chunks them, and indexes into
worker-rights-vectors. Elasticsearch calls Jina v5 automatically via the
semantic_text inference endpoint — no manual embedding needed.

Usage: python ingestion/embed_and_index.py
"""
import hashlib
import os
import time

from dotenv import load_dotenv
from elasticsearch import Elasticsearch, helpers

load_dotenv()

SOURCE = "worker-rights-docs"
TARGET = "worker-rights-vectors"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100
BATCH_SIZE = 10  # small batches — each doc triggers a Jina API call via ES


def get_client():
    return Elasticsearch(os.environ["ES_URL"], api_key=os.environ["ES_API_KEY"])


def chunk(text: str) -> list[str]:
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start : start + CHUNK_SIZE])
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return [c for c in chunks if len(c.strip()) > 50]


def doc_id(url: str, i: int) -> str:
    return hashlib.md5(f"{url}:{i}".encode()).hexdigest()


def run():
    es = get_client()
    total = 0
    batch = []

    hits = es.search(index=SOURCE, body={"query": {"match_all": {}}, "size": 1000})["hits"]["hits"]
    for hit in hits:
        src = hit["_source"]
        url = src.get("url", "")
        title = src.get("title", "")
        body = src.get("body", "")
        domain = src.get("source_domain", "")

        for i, chunk_text in enumerate(chunk(body)):
            batch.append({
                "_index": TARGET,
                "_id": doc_id(url, i),
                "_source": {
                    "url": url,
                    "title": title,
                    "source_domain": domain,
                    "body": f"{title}\n\n{chunk_text}" if i == 0 else chunk_text,
                },
            })

            if len(batch) >= BATCH_SIZE:
                _, errors = helpers.bulk(es, batch, raise_on_error=False, request_timeout=60)
                if errors:
                    print(f"  {len(errors)} chunks failed (rate limit), skipping")
                total += len(batch)
                print(f"Indexed {total} chunks...")
                batch.clear()
                time.sleep(7)  # 100 req/min limit, 10 per batch → 1 batch per 6s

    if batch:
        helpers.bulk(es, batch, raise_on_error=False, request_timeout=60)
        total += len(batch)

    print(f"Done. Total chunks indexed: {total}")
    print(f"Docs in {TARGET}:", es.count(index=TARGET)["count"])


if __name__ == "__main__":
    run()
