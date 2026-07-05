"""Budget-bounded recall engine.

Strategy:
1. Embed query (Qwen text-embedding-v3)
2. Cosine-similarity over active episodic + semantic memories
3. Re-rank top candidates by (similarity * retention * salience)
4. Ask Qwen to do final relevance rerank on the top-K
5. Pack memories into token_budget (FIFO by Qwen rank)

Returns RecallResult with the packed memories and stats.
"""
from __future__ import annotations
import math
from .models import EpisodicMemory, SemanticMemory, RecallResult
from .store import MemoryStore
from .forgetting import touch
from . import qwen_client as qwen

APPROX_TOKENS_PER_CHAR = 0.25
TOP_K_FOR_RERANK = 15


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _approx_tokens(text: str) -> int:
    return max(1, int(len(text) * APPROX_TOKENS_PER_CHAR))


def recall(
    query: str,
    store: MemoryStore,
    token_budget: int = 2048,
    session_id: str | None = None,
) -> RecallResult:
    query_emb = qwen.embed(query)

    # Load active memories from both tiers
    episodics = store.load_episodic(
        session_id=None,  # cross-session recall
        status_filter=["active", "soft_deleted"],
    )
    semantics = store.load_semantic(active_only=True)

    # Score each candidate
    candidates: list[tuple[float, str, object]] = []

    for m in episodics:
        sim = _cosine(query_emb, m.embedding) if m.embedding else 0.2
        score = sim * m.retention * (0.5 + m.salience * 0.5)
        candidates.append((score, m.content, m))

    for m in semantics:
        sim = _cosine(query_emb, m.embedding) if m.embedding else 0.3
        score = sim * m.confidence * 1.1  # slight semantic boost
        candidates.append((score, m.content, m))

    # Sort by composite score
    candidates.sort(key=lambda x: x[0], reverse=True)
    top_k = candidates[:TOP_K_FOR_RERANK]

    if not top_k:
        return RecallResult(
            memories=[], tokens_used=0,
            total_candidates=0, strategy="empty", budget_remaining=token_budget,
        )

    # Qwen final rerank
    texts = [c[1] for c in top_k]
    ranked_indices = qwen.rerank_for_budget(query, texts, token_budget)

    # Pack into budget
    packed: list[dict] = []
    tokens_used = 0
    for idx in ranked_indices:
        score, text, mem_obj = top_k[idx]
        cost = _approx_tokens(text)
        if tokens_used + cost > token_budget:
            break
        tokens_used += cost
        d = mem_obj.to_dict() if hasattr(mem_obj, "to_dict") else {"content": text}
        d["_recall_score"] = round(score, 4)
        packed.append(d)
        touch(mem_obj)

    # Persist access updates
    store.update_episodic_batch([c[2] for c in top_k if isinstance(c[2], EpisodicMemory)])

    return RecallResult(
        memories=packed,
        tokens_used=tokens_used,
        total_candidates=len(candidates),
        strategy="hybrid+qwen_rerank",
        budget_remaining=token_budget - tokens_used,
    )
