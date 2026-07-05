"""Tests for the Ebbinghaus forgetting engine."""
import time
import pytest
from src.memory.models import EpisodicMemory, MemoryStatus
from src.memory.forgetting import compute_retention, apply_forgetting, touch


def make_mem(salience=0.5, hours_old=0, access_count=0) -> EpisodicMemory:
    m = EpisodicMemory(content="test memory")
    m.salience = salience
    m.access_count = access_count
    now = time.time()
    m.last_accessed = now - hours_old * 3600
    m.created_at = m.last_accessed
    return m


def test_fresh_memory_retention_is_high():
    m = make_mem(hours_old=0)
    assert compute_retention(m) > 0.99


def test_old_low_salience_decays():
    m = make_mem(salience=0.1, hours_old=72)
    assert compute_retention(m) < 0.5


def test_high_salience_decays_slower():
    low = make_mem(salience=0.1, hours_old=48)
    high = make_mem(salience=0.9, hours_old=48)
    assert compute_retention(high) > compute_retention(low)


def test_accessed_memory_decays_slower():
    cold = make_mem(access_count=0, hours_old=48)
    hot = make_mem(access_count=10, hours_old=48)
    assert compute_retention(hot) > compute_retention(cold)


def test_apply_forgetting_marks_old_memories():
    memories = [
        make_mem(salience=0.05, hours_old=500),  # should be pruned
        make_mem(salience=0.5, hours_old=0),      # should stay active
    ]
    counts = apply_forgetting(memories)
    assert memories[0].status in (MemoryStatus.PRUNED, MemoryStatus.ARCHIVED, MemoryStatus.SOFT_DELETED)
    assert memories[1].status == MemoryStatus.ACTIVE


def test_touch_resets_decay():
    m = make_mem(salience=0.5, hours_old=48)
    retention_before = compute_retention(m)
    touch(m)
    retention_after = compute_retention(m)
    assert retention_after > retention_before


def test_retention_bounded_01():
    for hours in [0, 1, 10, 100, 1000]:
        m = make_mem(salience=0.5, hours_old=hours)
        r = compute_retention(m)
        assert 0.0 <= r <= 1.0
