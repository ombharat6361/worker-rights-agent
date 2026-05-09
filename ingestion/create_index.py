import os
from dotenv import load_dotenv
from elasticsearch import Elasticsearch

load_dotenv()

INDEX = "worker-rights-vectors"


def get_client():
    return Elasticsearch(os.environ["ES_URL"], api_key=os.environ["ES_API_KEY"])


def create_index():
    es = get_client()
    if es.indices.exists(index=INDEX):
        print(f"Index '{INDEX}' already exists")
        return
    es.indices.create(
        index=INDEX,
        body={
            "mappings": {
                "properties": {
                    "url":           {"type": "keyword"},
                    "title":         {"type": "text"},
                    "source_domain": {"type": "keyword"},
                    "body": {
                        "type": "semantic_text",
                        "inference_id": "jina-v5",
                    },
                }
            }
        },
    )
    print(f"Created index: {INDEX}")


if __name__ == "__main__":
    create_index()
