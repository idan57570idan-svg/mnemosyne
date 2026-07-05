"""Tests for Qwen mock client — validates mock determinism."""
import os
import pytest

os.environ["MOCK_MODE"] = "1"

from src.memory import qwen_client as qwen


def test_mock_embedding_dim():
    emb = qwen.embed("hello world")
    assert len(emb) == 1536


def test_mock_embedding_normalized():
    import math
    emb = qwen.embed("test")
    norm = math.sqrt(sum(v * v for v in emb))
    assert abs(norm - 1.0) < 1e-4


def test_mock_embedding_deterministic():
    a = qwen.embed("same text")
    b = qwen.embed("same text")
    assert a == b


def test_mock_embedding_different_inputs():
    a = qwen.embed("cat")
    b = qwen.embed("dog")
    assert a != b


def test_mock_salience_range():
    score = qwen.score_salience("I am allergic to peanuts")
    assert 0.0 <= score <= 1.0


def test_mock_consolidate_returns_list():
    facts = qwen.consolidate_episodes(["I like Python", "I prefer dark mode"])
    assert isinstance(facts, list)


def test_mock_resolve_contradictions_length():
    facts = ["I use Python", "I switched to Rust"]
    decisions = qwen.resolve_contradictions(facts)
    assert len(decisions) == len(facts)
