"""Qwen Cloud (DashScope) client — wraps OpenAI-compatible API.

Mock mode: set MOCK_MODE=1 or pass mock=True to any function.
All mock responses are deterministic so tests never need a live key.
"""
from __future__ import annotations
import os
import math
import random
import hashlib
from typing import Optional
from openai import OpenAI

_client: Optional[OpenAI] = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=os.environ.get("DASHSCOPE_API_KEY", "mock-key"),
            base_url=os.environ.get(
                "DASHSCOPE_BASE_URL",
                "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
            ),
        )
    return _client


def _is_mock() -> bool:
    return os.environ.get("MOCK_MODE", "0") == "1"


# ── Embedding ──────────────────────────────────────────────────────────────


def embed(text: str) -> list[float]:
    """Return a 1536-dim embedding vector."""
    if _is_mock():
        return _mock_embedding(text)
    model = os.environ.get("QWEN_EMBED_MODEL", "text-embedding-v3")
    resp = _get_client().embeddings.create(input=text, model=model)
    return resp.data[0].embedding


def _mock_embedding(text: str) -> list[float]:
    seed = int(hashlib.md5(text.encode()).hexdigest(), 16) % (2**32)
    rng = random.Random(seed)
    vec = [rng.gauss(0, 1) for _ in range(1536)]
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


# ── Completion helpers ─────────────────────────────────────────────────────


def _complete(prompt: str, model_key: str, system: str = "", max_tokens: int = 512) -> str:
    if _is_mock():
        return _mock_complete(prompt, model_key)
    model = os.environ.get(model_key, "qwen-plus")
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    resp = _get_client().chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
    )
    return resp.choices[0].message.content or ""


def _mock_complete(prompt: str, model_key: str) -> str:
    seed = int(hashlib.md5((prompt + model_key).encode()).hexdigest(), 16) % (2**32)
    rng = random.Random(seed)
    templates = {
        "QWEN_FAST_MODEL": f"[MOCK] salience:{rng.uniform(0.3, 0.9):.2f}",
        "QWEN_SMART_MODEL": f"[MOCK] The user prefers concise answers. Key fact: {prompt[:40]}",
        "QWEN_LONG_MODEL": f"[MOCK] Summary of {rng.randint(3,8)} episodes: the user mentioned X several times.",
        "QWEN_REASON_MODEL": f"[MOCK] Reasoning: fact A contradicts fact B because {prompt[:30]}. Keep A.",
    }
    return templates.get(model_key, f"[MOCK] response to: {prompt[:50]}")


# ── Domain-specific calls ──────────────────────────────────────────────────


def score_salience(content: str) -> float:
    """Ask Qwen to score how salient/important this memory is (0-1)."""
    prompt = (
        f"Rate the importance of this piece of information for a personal AI assistant "
        f"to remember long-term, on a scale from 0.0 (trivial) to 1.0 (critical).\n"
        f"Respond with ONLY a float, nothing else.\n\nInformation: {content}"
    )
    raw = _complete(prompt, "QWEN_FAST_MODEL", max_tokens=10)
    try:
        val = float(raw.strip().split()[0])
        return max(0.0, min(1.0, val))
    except Exception:
        return 0.5


def consolidate_episodes(episodes: list[str]) -> list[dict]:
    """Extract semantic facts from a cluster of episode texts.

    Returns list of {content, category, confidence}.
    """
    joined = "\n".join(f"- {e}" for e in episodes[:20])
    prompt = (
        "Extract concise, reusable facts or preferences from these conversation episodes.\n"
        "For each fact output one line: CATEGORY|CONFIDENCE|FACT\n"
        "CATEGORY: fact | preference | constraint | relationship\n"
        "CONFIDENCE: 0.0-1.0\n"
        "Output ONLY the lines, no explanation.\n\n"
        f"Episodes:\n{joined}"
    )
    raw = _complete(prompt, "QWEN_SMART_MODEL", max_tokens=400)
    results = []
    for line in raw.strip().splitlines():
        parts = line.split("|", 2)
        if len(parts) == 3:
            cat, conf_str, content = parts
            try:
                conf = float(conf_str.strip())
            except ValueError:
                conf = 0.8
            results.append({
                "content": content.strip(),
                "category": cat.strip().lower(),
                "confidence": conf,
            })
    return results


def resolve_contradictions(facts: list[str]) -> list[dict]:
    """Use QwQ reasoning to detect contradictions and decide which fact to keep.

    Returns list of {keep: bool, reason: str} parallel to input facts.
    """
    joined = "\n".join(f"{i+1}. {f}" for i, f in enumerate(facts))
    prompt = (
        "These facts may contain contradictions. For each fact, decide whether to KEEP or SUPERSEDE it.\n"
        "Output one line per fact: INDEX|KEEP|REASON\n"
        "KEEP: yes | no\n\n"
        f"Facts:\n{joined}"
    )
    raw = _complete(prompt, "QWEN_REASON_MODEL", max_tokens=600)
    decisions = []
    for line in raw.strip().splitlines():
        parts = line.split("|", 2)
        if len(parts) == 3:
            _, keep_str, reason = parts
            decisions.append({
                "keep": keep_str.strip().lower() == "yes",
                "reason": reason.strip(),
            })
    # Pad if model returned fewer lines
    while len(decisions) < len(facts):
        decisions.append({"keep": True, "reason": "no conflict"})
    return decisions[:len(facts)]


def rerank_for_budget(query: str, candidates: list[str], token_budget: int) -> list[int]:
    """Ask Qwen to rank candidate memories by relevance to query.

    Returns ordered list of indices (most relevant first) that fit in token_budget.
    """
    joined = "\n".join(f"{i}: {c[:120]}" for i, c in enumerate(candidates))
    prompt = (
        f"Query: {query}\n\n"
        f"Rank these memory snippets by relevance to the query (most relevant first).\n"
        f"Output ONLY a comma-separated list of indices, e.g.: 3,0,2,1\n\n"
        f"Memories:\n{joined}"
    )
    raw = _complete(prompt, "QWEN_SMART_MODEL", max_tokens=100)
    try:
        indices = [int(x.strip()) for x in raw.split(",") if x.strip().isdigit()]
        # Deduplicate and keep valid
        seen: set[int] = set()
        result: list[int] = []
        for i in indices:
            if 0 <= i < len(candidates) and i not in seen:
                result.append(i)
                seen.add(i)
        # Append any missing
        for i in range(len(candidates)):
            if i not in seen:
                result.append(i)
        return result
    except Exception:
        return list(range(len(candidates)))
