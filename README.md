# Mnemosyne — Cognitive Memory Fabric for Qwen Agents

> **Global AI Hackathon with Qwen Cloud 2026 — Track 1: MemoryAgent**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-24%2F24%20passing-brightgreen)](tests/)
[![Track](https://img.shields.io/badge/Track-1%20MemoryAgent-orange)](https://devpost.com)
[![Alibaba Cloud](https://img.shields.io/badge/Powered%20by-Alibaba%20Cloud-orange)](ALIBABA_CLOUD.md)

Mnemosyne gives any Qwen agent a **lifelong, self-pruning memory** — biologically inspired, production-ready, and proven with a reproducible benchmark.

---

## Submission Links

| Requirement | Link |
|-------------|------|
| **Code Repository** | https://github.com/idan57570idan-svg/mnemosyne |
| **Alibaba Cloud Proof (code file)** | [ALIBABA_CLOUD.md](ALIBABA_CLOUD.md) + [alibaba_cloud_proof.py](alibaba_cloud_proof.py) |
| **Architecture Diagram** | [submission_assets/architecture.png](submission_assets/architecture.png) |
| **Demo Video** | *(uploaded to YouTube — see Devpost submission)* |
| **Track** | Track 1: MemoryAgent |
| **License** | MIT — [LICENSE](LICENSE) |

---

## Architecture

![Architecture Diagram](submission_assets/architecture.png)

---

## The Problem

Every AI agent starts each session with amnesia. Naively feeding all history into the context window is expensive and noisy. Mnemosyne solves this with a biologically-inspired tiered memory architecture:

```
retention(t) = exp( -t / (stability × salience_boost × access_boost) )
```

Memories that aren't accessed or reinforced **decay naturally** — keeping the store clean, focused, and affordable.

---

## Memory Architecture

```
User/Agent Input
      │
      ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    Mnemosyne Core (FastAPI + LangGraph)              │
│                                                                      │
│  WRITE PATH                      SLEEP (Consolidation)              │
│  ─ ingest turn                   ─ cluster episodes                 │
│  ─ Qwen score salience    ──►    ─ Qwen-plus summarize              │
│  ─ embed (text-emb-v3)           ─ → semantic facts                 │
│  ─ store episodic                ─ QwQ resolve contradictions        │
│                                                                      │
│  READ PATH                       FORGETTING ENGINE                  │
│  ─ embed query                   ─ Ebbinghaus decay curve           │
│  ─ cosine × salience × ret       ─ ACTIVE→SOFT_DELETED→PRUNED       │
│  ─ Qwen final rerank             ─ salience + access reinforcement   │
│  ─ pack into token budget                                            │
└────────────────────────────┬────────────────────────────────────────┘
                             │
              ┌──────────────┼─────────────────┐
              ▼              ▼                  ▼
         DashScope         Tair           ApsaraDB RDS
        (Qwen models)   (Redis/vector)   (PostgreSQL)
              └──────────────┴─────────────────┘
                    Alibaba Cloud Infrastructure
```

---

## Memory Tiers

| Tier | Description | Lifetime |
|------|-------------|----------|
| **Working** | Raw recent turns | Minutes (TTL) |
| **Episodic** | Events + Qwen embeddings + Ebbinghaus decay | Hours–days |
| **Semantic** | Qwen-distilled facts/preferences | Persistent until superseded |
| **Archived** | Low-retention episodic | Soft-pruned |

---

## Qwen Models Used (via Alibaba Cloud DashScope)

| Model | Purpose |
|-------|---------|
| `qwen-turbo` | Per-turn salience scoring (fast + cheap) |
| `qwen-plus` | Consolidation, fact extraction, relevance reranking |
| `text-embedding-v3` | Episodic + query embeddings (1536-dim) |
| `qwq-32b` | Reasoning-based contradiction resolution |
| `qwen-long` | Long-context baseline for benchmark |

---

## Alibaba Cloud Infrastructure

| Service | Role |
|---------|------|
| **DashScope / Model Studio** | Qwen API inference |
| **Function Compute** | Serverless FastAPI host |
| **Tair (Redis-compatible)** | Working buffer + vector search |
| **ApsaraDB RDS (PostgreSQL)** | Episodic event persistence |

→ Full proof: [ALIBABA_CLOUD.md](ALIBABA_CLOUD.md)

---

## REST API

```
POST /remember        Store a memory (salience score + embed + persist)
POST /recall          Budget-bounded hybrid retrieval + Qwen rerank
POST /consolidate     Sleep-phase: cluster episodes → semantic facts
POST /forget          Apply Ebbinghaus decay pass
GET  /memory/inspect  Browse episodic / semantic store
GET  /stats           Store statistics
GET  /health          Health check
```

---

## Quick Start

```bash
# 1. Clone and install
git clone https://github.com/idan57570idan-svg/mnemosyne
cd mnemosyne
pip install -r requirements.txt

# 2. Run in offline mock mode (no API key needed)
MOCK_MODE=1 python main.py api
# → http://localhost:8000/docs

# 3. Run with Qwen Cloud
cp .env.example .env
# Edit .env: add DASHSCOPE_API_KEY=sk-xxxx
python main.py api

# 4. CLI
python main.py cli remember "I am allergic to peanuts"
python main.py cli recall "what are my allergies" --budget 512
python main.py cli consolidate
python main.py cli stats

# 5. Run the benchmark
python main.py bench

# 6. Verify Alibaba Cloud connections
python alibaba_cloud_proof.py --all
```

---

## Memory Olympics Benchmark

A scripted 200-turn scenario across 5 sessions comparing three strategies:

| Strategy | Description |
|----------|-------------|
| **Mnemosyne** | Tiered memory + Ebbinghaus decay + Qwen rerank |
| **Full Context** | Naive: dump all memories until budget fills |
| **Vanilla RAG** | Cosine similarity only, no decay/salience |

```bash
python main.py bench
# Output: bench/results/benchmark_results.png
```

![Benchmark Chart](bench/results/benchmark_results.png)

---

## Tests

```bash
pytest tests/ -v
# 24 passed
```

---

## Project Structure

```
mnemosyne/
├── src/
│   ├── memory/
│   │   ├── models.py         # EpisodicMemory, SemanticMemory, MemoryTier
│   │   ├── store.py          # SQLite/PostgreSQL persistence (MemoryStore)
│   │   ├── forgetting.py     # Ebbinghaus decay engine
│   │   ├── recall.py         # Budget-bounded hybrid retrieval
│   │   ├── consolidation.py  # Sleep-phase Qwen distillation
│   │   └── qwen_client.py    # DashScope API client (+ mock mode)
│   ├── agents/
│   │   └── memory_agent.py   # LangGraph state machine
│   ├── api/main.py           # FastAPI application
│   ├── cli/dashboard.py      # Rich terminal dashboard
│   └── report/html_report.py # Dark-theme HTML memory graph
├── bench/
│   ├── scenario.py           # 200-turn scripted scenario
│   └── run_bench.py          # Benchmark harness + matplotlib charts
├── tests/                    # 24 pytest tests (all pass)
├── deploy/
│   ├── fc_handler.py         # Alibaba Cloud Function Compute handler
│   └── deploy_instructions.md
├── submission_assets/
│   ├── architecture.png      # Architecture diagram
│   ├── Mnemosyne_Demo.mp4   # Demo video (2:19)
│   └── devpost_submission.md # Devpost copy-paste text
├── ALIBABA_CLOUD.md          # Alibaba Cloud proof (code + services)
├── alibaba_cloud_proof.py    # Live Alibaba Cloud verification script
├── main.py                   # Entry point (api / cli / bench)
└── requirements.txt
```

---

## License

MIT — see [LICENSE](LICENSE)

---

*Built with Qwen Cloud (DashScope) + Alibaba Cloud for the Global AI Hackathon 2026.*
*Track 1: MemoryAgent*
