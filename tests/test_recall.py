"""Tests for budget-bounded recall in mock mode."""
import os
import pytest

os.environ["MOCK_MODE"] = "1"

from src.memory.store import MemoryStore
from src.memory.models import EpisodicMemory
from src.memory import qwen_client as qwen
from src.memory.recall import recall


@pytest.fixture
def populated_store(tmp_path):
    store = MemoryStore(tmp_path / "recall.db")
    topics = [
        ("I am allergic to peanuts", 0.95),
        ("My dog is named Pixel", 0.7),
        ("The weather is nice today", 0.1),
        ("I prefer dark mode in IDEs", 0.6),
        ("I work at a fintech startup", 0.8),
    ]
    for content, salience in topics:
        m = EpisodicMemory(content=content, salience=salience)
        m.embedding = qwen.embed(content)
        store.save_episodic(m)
    return store


def test_recall_returns_results(populated_store):
    result = recall("allergies", populated_store, token_budget=512)
    assert len(result.memories) > 0


def test_recall_respects_token_budget(populated_store):
    result = recall("tell me everything", populated_store, token_budget=100)
    assert result.tokens_used <= 100


def test_recall_budget_remaining(populated_store):
    result = recall("query", populated_store, token_budget=2048)
    assert result.budget_remaining >= 0
    assert result.budget_remaining == 2048 - result.tokens_used


def test_recall_has_strategy(populated_store):
    result = recall("query", populated_store, token_budget=512)
    assert result.strategy != ""


def test_recall_empty_store(tmp_path):
    store = MemoryStore(tmp_path / "empty.db")
    result = recall("query", store, token_budget=512)
    assert result.memories == []
    assert result.tokens_used == 0
