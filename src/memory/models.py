"""Core data models for Mnemosyne memory tiers."""
from __future__ import annotations
import time
import uuid
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional


class MemoryTier(str, Enum):
    WORKING = "working"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    ARCHIVED = "archived"


class MemoryStatus(str, Enum):
    ACTIVE = "active"
    SOFT_DELETED = "soft_deleted"
    ARCHIVED = "archived"
    PRUNED = "pruned"


@dataclass
class EpisodicMemory:
    content: str
    tier: MemoryTier = MemoryTier.EPISODIC
    status: MemoryStatus = MemoryStatus.ACTIVE
    memory_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    created_at: float = field(default_factory=time.time)
    last_accessed: float = field(default_factory=time.time)
    access_count: int = 0
    salience: float = 0.5       # 0-1, scored by Qwen
    embedding: list[float] = field(default_factory=list)
    retention: float = 1.0      # 0-1, decays over time
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "memory_id": self.memory_id,
            "content": self.content,
            "tier": self.tier.value,
            "status": self.status.value,
            "session_id": self.session_id,
            "created_at": self.created_at,
            "last_accessed": self.last_accessed,
            "access_count": self.access_count,
            "salience": self.salience,
            "retention": self.retention,
            "metadata": self.metadata,
        }


@dataclass
class SemanticMemory:
    """A distilled fact/preference extracted from episodes by Qwen consolidation."""
    content: str
    source_ids: list[str] = field(default_factory=list)
    memory_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: float = field(default_factory=time.time)
    last_accessed: float = field(default_factory=time.time)
    access_count: int = 0
    confidence: float = 1.0
    embedding: list[float] = field(default_factory=list)
    category: str = "fact"   # fact | preference | constraint | relationship
    superseded_by: Optional[str] = None  # memory_id of newer fact that replaces this

    def to_dict(self) -> dict:
        return {
            "memory_id": self.memory_id,
            "content": self.content,
            "source_ids": self.source_ids,
            "created_at": self.created_at,
            "last_accessed": self.last_accessed,
            "access_count": self.access_count,
            "confidence": self.confidence,
            "category": self.category,
            "superseded_by": self.superseded_by,
        }


@dataclass
class RecallResult:
    memories: list[dict]
    tokens_used: int
    total_candidates: int
    strategy: str
    budget_remaining: int
