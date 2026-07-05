"""Tests for MemoryStore persistence."""
import pytest
import time
from pathlib import Path
from src.memory.store import MemoryStore
from src.memory.models import EpisodicMemory, SemanticMemory, MemoryStatus


@pytest.fixture
def store(tmp_path):
    return MemoryStore(tmp_path / "test.db")


def test_save_and_load_episodic(store):
    m = EpisodicMemory(content="I prefer Python", session_id="s1", salience=0.8)
    store.save_episodic(m)
    loaded = store.load_episodic(session_id="s1")
    assert len(loaded) == 1
    assert loaded[0].content == "I prefer Python"
    assert loaded[0].salience == pytest.approx(0.8)


def test_count_episodic(store):
    for i in range(5):
        store.save_episodic(EpisodicMemory(content=f"memory {i}"))
    assert store.count_episodic() == 5
    assert store.count_episodic("active") == 5


def test_update_episodic_status(store):
    m = EpisodicMemory(content="test")
    store.save_episodic(m)
    m.status = MemoryStatus.SOFT_DELETED
    m.retention = 0.2
    store.update_episodic_batch([m])
    loaded = store.load_episodic(status_filter=["soft_deleted"])
    assert len(loaded) == 1
    assert loaded[0].retention == pytest.approx(0.2)


def test_save_and_load_semantic(store):
    s = SemanticMemory(content="User prefers dark mode", confidence=0.95, category="preference")
    store.save_semantic(s)
    loaded = store.load_semantic()
    assert len(loaded) == 1
    assert loaded[0].content == "User prefers dark mode"
    assert loaded[0].category == "preference"


def test_semantic_superseded_excluded(store):
    old = SemanticMemory(content="User uses Python")
    store.save_semantic(old)
    new = SemanticMemory(content="User uses Rust")
    old.superseded_by = new.memory_id
    store.save_semantic(old)
    store.save_semantic(new)
    active = store.load_semantic(active_only=True)
    contents = [m.content for m in active]
    assert "User uses Rust" in contents
    assert "User uses Python" not in contents
