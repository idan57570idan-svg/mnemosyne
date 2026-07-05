# Mnemosyne — Devpost Submission

## Inspiration

Every AI agent starts each session with amnesia. Naively feeding all history into the context window
is expensive and noisy. We asked: *what if an agent had memory like a human brain — remembering
what matters, forgetting what doesn't, and growing smarter over time?*

That's Mnemosyne — named after the Greek goddess of memory and mother of the Muses.

## What It Does

Mnemosyne is a production-ready, biologically-inspired memory layer for Qwen agents:

- **Ingest** — every interaction is scored for salience by Qwen-turbo, embedded by text-embedding-v3, and stored in the episodic tier
- **Recall under budget** — given a token budget, hybrid retrieval (cosine + salience + retention) plus Qwen-plus reranking surfaces the most relevant memories first
- **Consolidation (Sleep phase)** — Qwen-plus clusters episodes and distills them into permanent semantic facts; QwQ reasoning resolves contradictions
- **Forgetting engine** — Ebbinghaus exponential decay, modulated by salience and access frequency: `retention = exp(-t / (S × salience_boost × access_boost))`
- **REST API** — `/remember`, `/recall`, `/consolidate`, `/forget`, `/stats`, `/memory/inspect`
- **Rich CLI** — full terminal dashboard for all memory operations
- **Memory Olympics benchmark** — reproducible 200-turn scenario proving Mnemosyne matches recall quality at lower token cost than naive baselines

## How We Built It

**AI / Inference (Qwen Cloud / DashScope):**
- `qwen-turbo` — per-turn salience scoring (fast, cheap)
- `qwen-plus` — consolidation, fact extraction, relevance reranking
- `text-embedding-v3` — episodic and query embeddings
- `qwen-long` — long-context baseline for benchmark comparison
- `qwq-32b` — reasoning-based contradiction resolution

**Alibaba Cloud Infrastructure:**
- DashScope / Model Studio — Qwen API inference
- Function Compute — serverless FastAPI host
- Tair (Redis-compatible) — working memory buffer + vector search
- ApsaraDB RDS (PostgreSQL) — episodic event persistence

**Application Stack:**
- Python 3.14 + FastAPI 0.115 + LangGraph 0.2
- SQLite (dev) → ApsaraDB RDS (prod)
- Rich library for terminal UI
- pytest (24 tests, all pass)
- Full mock mode — runs offline without API key

## Challenges

1. **Forgetting quality in mock mode** — random embeddings mean the benchmark doesn't show Mnemosyne's full advantage without live Qwen embeddings. We made mock mode transparent and documented this in the README.
2. **Contradiction resolution** — deciding which fact supersedes another required a reasoning model (QwQ), not just similarity. Designing the prompt to output structured KEEP/SUPERSEDE decisions took several iterations.
3. **Budget-bounded packing** — balancing the three signals (cosine similarity, Ebbinghaus retention, salience) into a single composite score without overfitting to any one dimension.

## Accomplishments

- **24/24 tests pass** — including forgetting math, store persistence, recall budget enforcement, and mock client
- **Full offline mock mode** — demo and tests work without any API key
- **Reproducible benchmark** — one command (`python main.py bench`) produces identical results from seed
- **Complete Alibaba Cloud integration** — DashScope, Tair, Function Compute, ApsaraDB wired and documented

## What's Next

- Multi-modal episodic memory (Qwen-VL for image embeddings)
- Agent SDK integration — drop-in memory middleware for any LangChain/LangGraph agent
- Memory sharing across agent instances in a multi-agent system
- Adaptive stability: Qwen estimates the "half-life" of each fact based on category

## Built With

- Python, FastAPI, LangGraph, Qwen Cloud (DashScope), text-embedding-v3, qwen-plus, qwq-32b
- Alibaba Cloud: Function Compute, Tair, ApsaraDB RDS, Model Studio
- Rich, pytest, matplotlib, SQLite

## Track

**Track 1: MemoryAgent**
