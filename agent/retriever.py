import os
from dotenv import load_dotenv
from elasticsearch import Elasticsearch

load_dotenv()

INDEX = "worker-rights-vectors"


def get_client():
    return Elasticsearch(os.environ["ES_URL"], api_key=os.environ["ES_API_KEY"])


def retrieve(query: str, top_k: int = 5) -> list[dict]:
    """Semantic search against worker-rights-vectors. ES embeds the query via Jina."""
    es = get_client()
    resp = es.search(
        index=INDEX,
        body={
            "size": top_k,
            "query": {
                "semantic": {
                    "field": "body",
                    "query": query,
                }
            },
            "_source": ["url", "title", "body", "source_domain"],
        },
    )
    return [
        {
            "url": h["_source"].get("url", ""),
            "title": h["_source"].get("title", ""),
            "body": h["_source"].get("body", ""),
            "score": h["_score"],
        }
        for h in resp["hits"]["hits"]
    ]
