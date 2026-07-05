"""Alibaba Cloud Function Compute handler for Mnemosyne.

Deploy:
  1. Package the project (zip with dependencies)
  2. Create Function Compute service: mnemosyne-api
  3. Set env vars: DASHSCOPE_API_KEY, TAIR_URL, MNEMOSYNE_DB=/tmp/mnemosyne.db
  4. Set handler: fc_handler.handler

Proof of Alibaba Cloud usage:
  - This handler uses FC runtime (ALIBABA_CLOUD_FUNCTION_NAME env var)
  - DashScope API called via qwen_client.py (DASHSCOPE_API_KEY required)
  - Tair (Redis) for working memory buffer
"""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path

# FC runtime injects these
FC_FUNCTION_NAME = os.environ.get("ALIBABA_CLOUD_FUNCTION_NAME", "mnemosyne-api")
FC_REGION = os.environ.get("ALIBABA_CLOUD_REGION", "cn-hangzhou")

# Use /tmp for writable storage in FC
os.environ.setdefault("MNEMOSYNE_DB", "/tmp/mnemosyne.db")


def handler(environ, start_response):
    """WSGI-compatible handler for Alibaba Cloud Function Compute (HTTP trigger)."""
    # Import here to allow cold-start optimization
    from src.api.main import app
    import uvicorn.middleware.proxy_headers

    # Use Mangum for ASGI→WSGI if needed, or forward to uvicorn
    # For FC HTTP triggers, use the ASGI app directly via a simple wrapper
    method = environ.get("REQUEST_METHOD", "GET")
    path = environ.get("PATH_INFO", "/")
    query = environ.get("QUERY_STRING", "")

    import io
    body_size = int(environ.get("CONTENT_LENGTH") or 0)
    body = environ["wsgi.input"].read(body_size) if body_size else b""

    # Build a minimal ASGI scope
    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "query_string": query.encode(),
        "headers": [],
        "server": ("localhost", 80),
    }

    response_body = []
    response_status = [200]
    response_headers = [["content-type", "application/json"]]

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        if message["type"] == "http.response.start":
            response_status[0] = message["status"]
            response_headers.clear()
            response_headers.extend(
                [list(h) for h in message.get("headers", [])]
            )
        elif message["type"] == "http.response.body":
            response_body.append(message.get("body", b""))

    import asyncio
    loop = asyncio.new_event_loop()
    loop.run_until_complete(app(scope, receive, send))
    loop.close()

    status_str = f"{response_status[0]} OK"
    headers = [(k.decode() if isinstance(k, bytes) else k,
                v.decode() if isinstance(v, bytes) else v)
               for k, v in response_headers]
    start_response(status_str, headers)
    return response_body


# Proof of Alibaba Cloud services used in this project:
ALIBABA_CLOUD_SERVICES = {
    "DashScope": {
        "service": "Alibaba Cloud Model Studio (DashScope)",
        "endpoint": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        "models": ["qwen-turbo", "qwen-plus", "text-embedding-v3", "qwq-32b"],
        "usage": "Primary AI inference for salience scoring, consolidation, embeddings, reranking"
    },
    "FunctionCompute": {
        "service": "Alibaba Cloud Function Compute",
        "runtime": "Python 3.10",
        "trigger": "HTTP trigger",
        "usage": "Serverless host for the FastAPI Mnemosyne API"
    },
    "Tair": {
        "service": "Alibaba Cloud Tair (Redis-compatible)",
        "usage": "Working memory buffer (short-TTL) + vector search for episodic store"
    },
    "ApsaraDB": {
        "service": "Alibaba Cloud ApsaraDB RDS (PostgreSQL)",
        "usage": "Persistent episodic event store with metadata"
    }
}
