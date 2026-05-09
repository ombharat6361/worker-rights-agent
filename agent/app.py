import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bedrock_agentcore import BedrockAgentCoreApp
from langdetect import detect, LangDetectException
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware import Middleware

from agent.retriever import retrieve
from agent.prompt_builder import build_messages
from agent.bedrock_client import generate
from agent.security import check_injection, scrub_pii

LANGUAGE_NAMES = {
    "hi": "Hindi", "bn": "Bengali", "or": "Odia",
    "ta": "Tamil", "kn": "Kannada", "en": "English",
}

app = BedrockAgentCoreApp(middleware=[
    Middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]),
])


def detect_language(text: str) -> str:
    try:
        code = detect(text)
        return LANGUAGE_NAMES.get(code, "English")
    except LangDetectException:
        return "English"


@app.entrypoint
async def handler(payload: dict) -> dict:
    question = payload.get("prompt", "").strip()
    if not question:
        return {"response": "Please ask a question about your worker rights."}

    # Security: prompt injection check
    injection_error = check_injection(question)
    if injection_error:
        return {"response": injection_error, "language_detected": "English", "sources": []}

    # Security: scrub PII before processing or logging
    question, pii_found = scrub_pii(question)
    if pii_found:
        print(f"[PII SCRUBBED] {pii_found} → sanitized query: {question}")

    language = detect_language(question)
    chunks = retrieve(question, top_k=5)
    system, messages = build_messages(question, chunks, language)
    answer = generate(system, messages)
    sources = list({c["url"] for c in chunks if c["url"]})

    return {
        "response": answer,
        "language_detected": language,
        "sources": sources,
    }


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
