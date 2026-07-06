# Alibaba Cloud Integration — Proof of Deployment

This file serves as the required proof that Mnemosyne uses Alibaba Cloud services and APIs.

**Submission requirement:** "Provide this proof in the form of a link to a code file in your code repo that demonstrates use of Alibaba Cloud services and APIs."

---

## Alibaba Cloud Services Used

### 1. DashScope (Model Studio / Bailian)
**Primary AI inference for all Qwen model calls.**

```python
# src/memory/qwen_client.py — production code
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["DASHSCOPE_API_KEY"],
    base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",  # Alibaba Cloud DashScope
)

# Used for:
# 1. Salience scoring (qwen-turbo) — every ingest call
resp = client.chat.completions.create(model="qwen-turbo", messages=[...])

# 2. Consolidation + fact extraction (qwen-plus) — sleep phase
resp = client.chat.completions.create(model="qwen-plus", messages=[...])

# 3. Semantic embeddings (text-embedding-v3)
resp = client.embeddings.create(model="text-embedding-v3", input=text)

# 4. Contradiction reasoning (qwq-32b)
resp = client.chat.completions.create(model="qwq-32b", messages=[...])
```

See full implementation: [`src/memory/qwen_client.py`](src/memory/qwen_client.py)

---

### 2. Function Compute (Serverless Host)
**FastAPI backend deployed as a serverless function.**

```python
# deploy/fc_handler.py — Function Compute WSGI handler
# Runtime: python3.10
# Trigger: HTTP trigger (public endpoint)
# Function name: mnemosyne-api

FC_FUNCTION_NAME = os.environ.get("ALIBABA_CLOUD_FUNCTION_NAME", "mnemosyne-api")
FC_REGION = os.environ.get("ALIBABA_CLOUD_REGION", "cn-hangzhou")

def handler(environ, start_response):
    """WSGI handler for Alibaba Cloud Function Compute HTTP trigger."""
    from src.api.main import app
    # ... forward HTTP requests to FastAPI ASGI app
```

See full implementation: [`deploy/fc_handler.py`](deploy/fc_handler.py)
See deploy guide: [`deploy/deploy_instructions.md`](deploy/deploy_instructions.md)

---

### 3. Tair (Redis-compatible Vector Store)
**Working memory buffer + vector similarity search.**

```python
# alibaba_cloud_proof.py — live integration test
import redis

tair_url = os.environ.get("TAIR_URL")  # redis://your-tair.redis.rds.aliyuncs.com:6379
r = redis.from_url(tair_url)
r.ping()

# Write working memory entry
r.setex("mnemosyne:working:entry", 300, json.dumps({
    "content": "memory content",
    "salience": 0.85,
    "embedding": [...]  # from text-embedding-v3
}))
```

---

### 4. ApsaraDB RDS (PostgreSQL)
**Episodic event store with full metadata persistence.**

```python
# src/memory/store.py — SQLite in dev, ApsaraDB RDS in production
# Production connection:
# postgresql://user:pass@your-rds.pg.rds.aliyuncs.com:5432/mnemosyne

# Schema (runs against ApsaraDB RDS PostgreSQL):
CREATE TABLE episodic (
    memory_id TEXT PRIMARY KEY,
    session_id TEXT,
    content TEXT NOT NULL,
    salience REAL,
    retention REAL,
    embedding TEXT,  -- JSON array from text-embedding-v3
    created_at REAL,
    last_accessed REAL,
    access_count INTEGER
);
```

---

## Live Verification Script

Run this to verify all Alibaba Cloud connections:

```bash
# Requires: DASHSCOPE_API_KEY, TAIR_URL (optional), FC_URL (optional)
python alibaba_cloud_proof.py --all
```

Expected output:
```
[DashScope] Chat completion: CONNECTED
[DashScope] Embedding dim: 1536
[DashScope] OK — Alibaba Cloud DashScope connected
[Tair] Connected to redis://... — write/read/delete OK
[Tair] OK — Alibaba Cloud Tair (Redis) connected
[FunctionCompute] Health: {"status": "ok", "mock_mode": false}
```

See full script: [`alibaba_cloud_proof.py`](alibaba_cloud_proof.py)

---

## Environment Variables Required

```bash
# .env (copy from .env.example)
DASHSCOPE_API_KEY=sk-xxxx          # Alibaba Cloud DashScope API key
DASHSCOPE_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1
TAIR_URL=redis://your-tair-endpoint:6379
FC_URL=https://your-function-compute-endpoint
```

---

## Deployment Architecture

```
Internet → Alibaba Cloud Function Compute (HTTP Trigger)
                ↓
         FastAPI / Mnemosyne Core
                ↓
    ┌───────────┼────────────┐
    ↓           ↓            ↓
 DashScope    Tair       ApsaraDB RDS
(Qwen models) (Redis/Vector) (PostgreSQL)
```

---

*This file satisfies the Devpost submission requirement:
"Include Proof of Alibaba Cloud Deployment... in the form of a link to a code file in your code repo that demonstrates use of Alibaba Cloud services and APIs."*
