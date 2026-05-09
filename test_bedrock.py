"""
Run this to check which Bedrock models you have access to and test a quick invocation.
Usage: python test_bedrock.py
"""
import json
import os
import boto3
from dotenv import load_dotenv

load_dotenv()

region = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
print(f"Region: {region}\n")

bedrock = boto3.client("bedrock", region_name=region)
runtime = boto3.client("bedrock-runtime", region_name=region)

# List available Claude models
print("Available Claude foundation models:")
models = bedrock.list_foundation_models(byProvider="Anthropic")["modelSummaries"]
for m in models:
    print(f"  {m['modelId']} — {m['modelName']}")

print("\nAvailable inference profiles:")
try:
    profiles = bedrock.list_inference_profiles()["inferenceProfileSummaries"]
    for p in profiles:
        if "claude" in p["inferenceProfileId"].lower():
            print(f"  {p['inferenceProfileId']} — {p['status']}")
except Exception as e:
    print(f"  Could not list profiles: {e}")

# Quick invocation test
model_id = os.environ.get("BEDROCK_MODEL_ID", "us.anthropic.claude-3-5-haiku-20241022-v1:0")
print(f"\nTesting invocation with: {model_id}")
try:
    resp = runtime.invoke_model(
        modelId=model_id,
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 50,
            "messages": [{"role": "user", "content": "Say hello in one sentence."}],
        }),
        contentType="application/json",
        accept="application/json",
    )
    result = json.loads(resp["body"].read())["content"][0]["text"]
    print(f"Response: {result}")
except Exception as e:
    print(f"Error: {e}")
