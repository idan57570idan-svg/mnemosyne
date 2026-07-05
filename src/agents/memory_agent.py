"""LangGraph memory agent — wraps write/recall/consolidate into a state machine."""
from __future__ import annotations
import time
from typing import TypedDict, Annotated
import operator
from langgraph.graph import StateGraph, END
from src.memory.store import MemoryStore
from src.memory.models import EpisodicMemory, MemoryStatus
from src.memory.forgetting import apply_forgetting
from src.memory.recall import recall as do_recall
from src.memory.consolidation import run_consolidation
from src.memory import qwen_client as qwen


class AgentState(TypedDict):
    action: str                     # "ingest" | "recall" | "consolidate" | "forget"
    content: str
    session_id: str
    token_budget: int
    result: Annotated[list, operator.add]
    store: MemoryStore


def _node_ingest(state: AgentState) -> dict:
    store: MemoryStore = state["store"]
    content = state["content"]
    session_id = state.get("session_id", "default")

    salience = qwen.score_salience(content)
    embedding = qwen.embed(content)

    mem = EpisodicMemory(
        content=content,
        session_id=session_id,
        salience=salience,
        embedding=embedding,
        created_at=time.time(),
        last_accessed=time.time(),
    )
    store.save_episodic(mem)

    return {"result": [{
        "action": "ingest",
        "memory_id": mem.memory_id,
        "salience": salience,
        "status": "stored",
    }]}


def _node_recall(state: AgentState) -> dict:
    store: MemoryStore = state["store"]
    query = state["content"]
    budget = state.get("token_budget", 2048)

    result = do_recall(query, store, token_budget=budget, session_id=state.get("session_id"))

    return {"result": [{
        "action": "recall",
        "memories": result.memories,
        "tokens_used": result.tokens_used,
        "total_candidates": result.total_candidates,
        "strategy": result.strategy,
        "budget_remaining": result.budget_remaining,
    }]}


def _node_consolidate(state: AgentState) -> dict:
    store: MemoryStore = state["store"]
    stats = run_consolidation(store)
    return {"result": [{"action": "consolidate", **stats}]}


def _node_forget(state: AgentState) -> dict:
    store: MemoryStore = state["store"]
    memories = store.load_episodic(status_filter=["active", "soft_deleted", "archived"])
    counts = apply_forgetting(memories)
    store.update_episodic_batch(memories)
    return {"result": [{"action": "forget", **counts}]}


def _route(state: AgentState) -> str:
    return state["action"]


def build_graph() -> StateGraph:
    g = StateGraph(AgentState)
    g.add_node("ingest", _node_ingest)
    g.add_node("recall", _node_recall)
    g.add_node("consolidate", _node_consolidate)
    g.add_node("forget", _node_forget)

    g.set_conditional_entry_point(_route, {
        "ingest": "ingest",
        "recall": "recall",
        "consolidate": "consolidate",
        "forget": "forget",
    })

    for node in ("ingest", "recall", "consolidate", "forget"):
        g.add_edge(node, END)

    return g.compile()


# Module-level compiled graph
_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


def run(action: str, content: str = "", session_id: str = "default",
        token_budget: int = 2048, store: MemoryStore | None = None) -> dict:
    if store is None:
        store = MemoryStore()
    graph = get_graph()
    result = graph.invoke({
        "action": action,
        "content": content,
        "session_id": session_id,
        "token_budget": token_budget,
        "result": [],
        "store": store,
    })
    return result["result"][-1] if result["result"] else {}
