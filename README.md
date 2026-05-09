# Karnataka Worker Rights Assistant

A multilingual AI agent that helps migrant workers in Karnataka understand their legal rights — minimum wage, PF, ESI, BOCW registration, and complaint mechanisms — by answering questions in **Hindi, Bengali, Odia, Tamil, Kannada,** and **English**, with citations to official government sources.

## Problem

Lakhs of migrant workers in Bengaluru (construction, gig, domestic) cannot access their legal rights because official information is published in English on government portals they cannot read. This agent bridges that gap.

## Architecture

```
[Govt Portals]                    [User Query in any language]
      |                                      |
[Elastic Open Crawler]             [Language Detection (langdetect)]
      |                                      |
[Elasticsearch: worker-rights-docs]   [PII Scrubbing + Injection Detection]
      |                                      |
[Chunking + Jina v5 Embeddings]       [Semantic Search (Elasticsearch)]
      |                                      |
[Elasticsearch: worker-rights-vectors] [Prompt Builder (grounded, cited)]
                                             |
                                      [Claude on Amazon Bedrock]
                                             |
                                      [Multilingual Answer + Source URLs]
```

## Tech Stack

| Component | Technology |
|---|---|
| Web Crawling | Elastic Open Crawler (Docker) |
| Embeddings | Jina v5 (`jina-embeddings-v3`) via Elastic Inference Service |
| Vector Store | Elasticsearch (`semantic_text` field type) |
| Search | Semantic search via Elasticsearch |
| Orchestration | AWS Bedrock AgentCore (`BedrockAgentCoreApp`) |
| LLM | Claude on Amazon Bedrock |
| Security | Prompt injection detection, PII scrubbing (Aadhaar, phone, UPI, bank accounts, IFSC) |
| Frontend | Vanilla HTML + Tailwind CSS + marked.js |
| Deployment | Amazon EC2 |

## Project Structure

```
hackathon/
├── agent/
│   ├── app.py              # BedrockAgentCoreApp entrypoint
│   ├── retriever.py         # Elasticsearch semantic search
│   ├── prompt_builder.py    # Grounded system prompt with citations
│   ├── bedrock_client.py    # Claude on Bedrock wrapper
│   └── security.py          # Prompt injection + PII scrubbing
├── ingestion/
│   ├── create_index.py      # Creates ES index with semantic_text mapping
│   ├── embed_and_index.py   # Chunks crawled docs, indexes to ES
│   └── crawler.py           # Fallback Python crawler
├── crawler/
│   ├── crawler.yml          # Elastic Open Crawler config (5 govt domains)
│   ├── docker-compose.yml   # Runs crawler container
│   └── run.py               # Resolves env vars and launches crawler
├── ui/
│   └── index.html           # Chat interface
├── pyproject.toml
└── .env.example
```

## Data Sources

The crawler indexes pages from 5 official government portals:

| Portal | Content |
|---|---|
| `labour.karnataka.gov.in` | Karnataka labour circulars, minimum wage notifications |
| `labour.gov.in` | Central ministry acts (Code on Wages, EPF, Social Security) |
| `esic.gov.in` | ESI contribution rates, benefits |
| `epfo.gov.in` | Provident Fund rules and circulars |
| `karbwwb.karnataka.gov.in` | Karnataka Building & Other Construction Workers Welfare Board |

## Setup

### Prerequisites

- Python 3.10+
- [uv](https://github.com/astral-sh/uv) package manager
- Docker (for Elastic Open Crawler)
- AWS account with Bedrock access
- Elasticsearch Cloud account
- Jina API key

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure environment

Copy `.env.example` to `.env` and fill in:

```
ES_URL=https://your-elasticsearch-url:443
ES_API_KEY=your-elasticsearch-api-key
JINA_API_KEY=your-jina-api-key
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your-aws-key
AWS_SECRET_ACCESS_KEY=your-aws-secret
BEDROCK_MODEL_ID=us.anthropic.claude-3-5-haiku-20241022-v1:0
```

### 3. Run the crawler

```bash
uv run python crawler/run.py
```

### 4. Create the vector index and embed documents

```bash
uv run python ingestion/create_index.py
uv run python ingestion/embed_and_index.py
```

### 5. Start the agent

```bash
uv run python agent/app.py
```

The agent runs on `http://localhost:8080`.

### 6. Open the UI

Open `ui/index.html` in a browser. The chat interface connects to the agent at `/invocations`.

## Security Features

**Prompt Injection Detection** — Regex-based detection of known jailbreak patterns (e.g., "ignore previous instructions", "you are now", "reveal your prompt"). Blocked queries receive a safe fallback response.

**PII Scrubbing** — Automatically detects and masks sensitive information before processing:
- Aadhaar numbers (12-digit)
- Indian mobile numbers (10-digit, prefix 6-9)
- UPI IDs / email addresses
- Bank account numbers (9-18 digit)
- IFSC codes

## Example Queries

| Language | Query |
|---|---|
| English | "What is the minimum wage for construction workers in Karnataka?" |
| Hindi | "मुझे PF के बारे में बताओ" |
| Bengali | "ESI সম্পর্কে আমাকে বলুন" |
| Tamil | "ESI திட்டத்தில் என்ன சலுகைகள் கிடைக்கும்?" |
| Odia | "ନ୍ୟୂନତମ ମଜୁରି କ'ଣ?" |
| Kannada | "ಕರ್ನಾಟಕದಲ್ಲಿ ಕನಿಷ್ಠ ವೇತನ ಎಷ್ಟು?" |

## EC2 Deployment

```bash
# SSH into EC2
ssh -i your-key.pem ec2-user@<EC2_PUBLIC_IP>

# Clone and setup
git clone https://github.com/ombharat6361/worker-rights-agent.git
cd worker-rights-agent
pip install uv && uv sync

# Create .env with credentials
# Start agent
nohup uv run python agent/app.py > agent.log 2>&1 &

# Serve UI
cd ui && nohup python3 -m http.server 8000 --bind 0.0.0.0 &
```

Agent: `http://<EC2_IP>:8080` | UI: `http://<EC2_IP>:8000`

## License

MIT
