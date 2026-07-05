"""FastAPI application — Mnemosyne Memory API."""
from __future__ import annotations
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from src.memory.store import MemoryStore
from src.memory.forgetting import apply_forgetting
from src.memory.recall import recall as do_recall
from src.memory.consolidation import run_consolidation
from src.agents.memory_agent import run as agent_run

DB_PATH = Path(os.environ.get("MNEMOSYNE_DB", "mnemosyne.db"))
_store: MemoryStore | None = None


def get_store() -> MemoryStore:
    global _store
    if _store is None:
        _store = MemoryStore(DB_PATH)
    return _store


app = FastAPI(
    title="Mnemosyne",
    description="Cognitive Memory Fabric for Qwen Agents",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Schemas ───────────────────────────────────────────────────────────────


class IngestRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=8000)
    session_id: str = "default"


class RecallRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    token_budget: int = Field(default=2048, ge=128, le=32768)
    session_id: str = "default"


# ── Routes ────────────────────────────────────────────────────────────────


@app.get("/health")
def health():
    return {"status": "ok", "mock_mode": os.environ.get("MOCK_MODE", "0") == "1"}


@app.get("/stats")
def stats():
    store = get_store()
    return {
        "episodic_active": store.count_episodic("active"),
        "episodic_soft_deleted": store.count_episodic("soft_deleted"),
        "episodic_archived": store.count_episodic("archived"),
        "episodic_pruned": store.count_episodic("pruned"),
        "semantic_active": store.count_semantic(),
    }


@app.post("/remember")
def remember(req: IngestRequest):
    result = agent_run(
        action="ingest",
        content=req.content,
        session_id=req.session_id,
        store=get_store(),
    )
    return result


@app.post("/recall")
def recall_endpoint(req: RecallRequest):
    result = agent_run(
        action="recall",
        content=req.query,
        session_id=req.session_id,
        token_budget=req.token_budget,
        store=get_store(),
    )
    return result


@app.post("/consolidate")
def consolidate():
    result = agent_run(action="consolidate", store=get_store())
    return result


@app.post("/forget")
def forget():
    result = agent_run(action="forget", store=get_store())
    return result


@app.get("/memory/inspect")
def inspect(limit: int = 50, tier: str = "episodic"):
    store = get_store()
    if tier == "semantic":
        mems = store.load_semantic(active_only=False, limit=limit)
        return {"tier": "semantic", "count": len(mems), "memories": [m.to_dict() for m in mems]}
    else:
        mems = store.load_episodic(limit=limit)
        return {"tier": "episodic", "count": len(mems), "memories": [m.to_dict() for m in mems]}
