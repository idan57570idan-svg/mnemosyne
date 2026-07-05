"""Consolidation loop — "sleep" phase.

Groups episodes into clusters by semantic similarity, then asks Qwen
to distill each cluster into semantic facts. Detects contradictions
via QwQ reasoning model and marks superseded facts.
"""
from __future__ import annotations
import math
import time
from .models import EpisodicMemory, SemanticMemory, MemoryStatus
from .store import MemoryStore
from . import qwen_client as qwen

CLUSTER_SIMILARITY_THRESHOLD = 0.65
MIN_CLUSTER_SIZE = 2
MAX_EPISODES_PER_RUN = 100


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na and nb else 0.0


def _cluster_episodes(episodes: list[EpisodicMemory]) -> list[list[EpisodicMemory]]:
    """Greedy single-linkage clustering by embedding cosine similarity."""
    clusters: list[list[EpisodicMemory]] = []
    assigned = [False] * len(episodes)

    for i, ep in enumerate(episodes):
        if assigned[i]:
            continue
        cluster = [ep]
        assigned[i] = True
        for j, other in enumerate(episodes[i + 1:], start=i + 1):
            if assigned[j]:
                continue
            sim = _cosine(ep.embedding, other.embedding)
            if sim >= CLUSTER_SIMILARITY_THRESHOLD:
                cluster.append(other)
                assigned[j] = True
        clusters.append(cluster)

    return clusters


def run_consolidation(store: MemoryStore) -> dict:
    """Run one consolidation pass. Returns stats."""
    # Load recent active episodes not yet consolidated
    episodes = store.load_episodic(
        status_filter=["active"],
        limit=MAX_EPISODES_PER_RUN,
    )
    episodes = [e for e in episodes if e.embedding]  # need embeddings

    if not episodes:
        return {"clusters": 0, "new_facts": 0, "contradictions_resolved": 0}

    clusters = _cluster_episodes(episodes)
    new_facts = 0
    contradictions_resolved = 0

    # Load existing semantic facts for contradiction check
    existing_semantics = store.load_semantic(active_only=True)
    existing_contents = [s.content for s in existing_semantics]

    for cluster in clusters:
        if len(cluster) < MIN_CLUSTER_SIZE:
            continue

        texts = [e.content for e in cluster]
        extracted = qwen.consolidate_episodes(texts)

        for fact_dict in extracted:
            new_fact = SemanticMemory(
                content=fact_dict["content"],
                source_ids=[e.memory_id for e in cluster],
                confidence=fact_dict.get("confidence", 0.8),
                category=fact_dict.get("category", "fact"),
                created_at=time.time(),
                last_accessed=time.time(),
            )
            new_fact.embedding = qwen.embed(new_fact.content)

            # Contradiction check against existing facts
            if existing_contents:
                check_list = existing_contents[-20:] + [fact_dict["content"]]
                decisions = qwen.resolve_contradictions(check_list)
                last_decision = decisions[-1] if decisions else {"keep": True}

                if not last_decision.get("keep", True):
                    # New fact contradicts existing — supersede the old one
                    # Find closest existing fact (by similarity) and mark superseded
                    best_idx = max(
                        range(len(existing_semantics)),
                        key=lambda i: _cosine(new_fact.embedding, existing_semantics[i].embedding),
                        default=None,
                    )
                    if best_idx is not None:
                        old = existing_semantics[best_idx]
                        old.superseded_by = new_fact.memory_id
                        store.save_semantic(old)
                        contradictions_resolved += 1

            store.save_semantic(new_fact)
            existing_contents.append(new_fact.content)
            existing_semantics.append(new_fact)
            new_facts += 1

        # Mark episodes as consolidated (move to soft_deleted to allow forgetting)
        for e in cluster:
            if e.retention < 0.5:
                e.status = MemoryStatus.SOFT_DELETED
                store.update_episodic_batch([e])

    return {
        "clusters": len(clusters),
        "new_facts": new_facts,
        "contradictions_resolved": contradictions_resolved,
    }
