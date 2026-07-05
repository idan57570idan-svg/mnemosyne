"""Ebbinghaus-inspired forgetting engine.

retention(t) = e^(-t / (S * salience_boost))

where:
  t             = time since last access (hours)
  S             = stability factor (base = 24h)
  salience_boost = 1 + salience * 3   (high-salience memories decay slower)
  access_boost   = 1 + log1p(access_count) * 0.5

Memories are cycled:  ACTIVE → soft_deleted → archived → pruned
"""
from __future__ import annotations
import math
import time
from .models import EpisodicMemory, MemoryStatus


BASE_STABILITY_HOURS = 24.0
SOFT_DELETE_THRESHOLD = 0.25
ARCHIVE_THRESHOLD = 0.10
PRUNE_THRESHOLD = 0.02


def compute_retention(memory: EpisodicMemory, now: float | None = None) -> float:
    now = now or time.time()
    hours_since_access = (now - memory.last_accessed) / 3600.0
    if hours_since_access <= 0:
        return 1.0

    salience_boost = 1.0 + memory.salience * 3.0
    access_boost = 1.0 + math.log1p(memory.access_count) * 0.5
    stability = BASE_STABILITY_HOURS * salience_boost * access_boost
    retention = math.exp(-hours_since_access / stability)
    return max(0.0, min(1.0, retention))


def apply_forgetting(memories: list[EpisodicMemory], now: float | None = None) -> dict:
    """Update retention scores and advance status for each memory.

    Returns summary: {soft_deleted, archived, pruned, active}
    """
    now = now or time.time()
    counts = {"soft_deleted": 0, "archived": 0, "pruned": 0, "active": 0}

    for m in memories:
        if m.status == MemoryStatus.PRUNED:
            continue

        retention = compute_retention(m, now)
        m.retention = retention

        prev_status = m.status
        if retention < PRUNE_THRESHOLD:
            m.status = MemoryStatus.PRUNED
            counts["pruned"] += 1
        elif retention < ARCHIVE_THRESHOLD:
            m.status = MemoryStatus.ARCHIVED
            counts["archived"] += 1
        elif retention < SOFT_DELETE_THRESHOLD:
            m.status = MemoryStatus.SOFT_DELETED
            counts["soft_deleted"] += 1
        else:
            m.status = MemoryStatus.ACTIVE
            counts["active"] += 1

    return counts


def touch(memory: EpisodicMemory) -> None:
    """Strengthen a memory on access — resets decay clock and increments count."""
    memory.last_accessed = time.time()
    memory.access_count += 1
    memory.retention = compute_retention(memory)
