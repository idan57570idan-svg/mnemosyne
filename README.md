# Mnemosyne — Cognitive Memory Fabric for Qwen Agents

> *"The measure of intelligence is the ability to change."* — Attributed to Einstein

Mnemosyne is a **biologically-inspired, tiered memory layer** that gives any Qwen agent a lifelong, self-pruning memory — and proves it with a reproducible benchmark.

Built for the **Global AI Hackathon with Qwen Cloud — Track 1: MemoryAgent**.

![Architecture](submission_assets/architecture.png)

---

## The Problem

Most LLM agents have no memory beyond their context window. Naively injecting all past interactions as context is:
- **Expensive** — token costs grow linearly with history
- **Noisy** — irrelevant information degrades recall quality
- **Static** — old, contradicted, or trivial facts never go away

Mnemosyne solves this by modeling how human memory actually works.

---

## Architecture

```
User / Agent Input
        │
        ▼
┌───────────────────────────────────────────────────────┐
│              Mnemosyne Core (FastAPI + LangGraph)       │
│                                                         │
│  WRITE PATH              SLEEP (Consolidation)          │
│  ─────────               ───────────────────           │
│  ingest turn             cluster episodes               │
│  Qwen salience score  →  Qwen summarize                │
│  embed (Qwen emb-v3)     → semantic facts              │
│  write episodic          QwQ contradiction resolve     │
│                                                         │
│  READ PATH               FORGETTING ENGINE             │
│  ─────────               ─────────────────            │
│  embed query             Ebbinghaus decay curve        │
│  cosine + salience       retention = e^(-t/stability)  │
│  Qwen final rerank       soft-delete → archive → prune │
│  pack into budget                                       │
└───────────────────────────────────────────────────────┘
        │                           │
        ▼                           ▼
  DashScope API              Alibaba Cloud Storage
  (Qwen models)              Tair (Redis) + ApsaraDB RDS
```

### Memory Tiers

| Tier | Description | Lifetime |
|------|-------------|----------|
| **Working** | Raw recent turns | Minutes (TTL) |
| **Episodic** | Events with salience + embeddings | Hours–days (Ebbinghaus decay) |
| **Semantic** | Qwen-distilled facts/preferences | Persistent until superseded |
| **Archived** | Low-retention episodic | Soft-pruned |

### Forgetting Engine

Retention follows a modified Ebbinghaus forgetting curve:

```
retention(t) = exp(-t / (S × salience_boost × access_boost))

where:
  t             = hours since last access
  S             = base stability (24h)
  salience_boost = 1 + salience × 3    (important memories decay slower)
  access_boost  = 1 + log(1 + accesses) × 0.5
```

Memories cycle through: `ACTIVE → SOFT_DELETED → ARCHIVED → PRUNED`

---

## Qwen Models Used

| Model | Purpose |
|-------|---------|
| `qwen-turbo` | Per-turn salience scoring (fast + cheap) |
| `qwen-plus` | Consolidation, reranking, fact extraction |
| `text-embedding-v3` | Episodic + query embeddings |
| `qwen-long` | Long-context baseline comparison |
| `qwq-32b` | Contradiction resolution (reasoning) |

---

## Alibaba Cloud Services

| Service | Role |
|---------|------|
| **DashScope / Model Studio** | Qwen API (primary AI inference) |
| **Function Compute** | FastAPI serverless host |
| **Tair (Redis-compatible)** | Working buffer + vector search |
| **ApsaraDB RDS (PostgreSQL)** | Episodic event store |

---

## API

```
POST /remember        Store a memory (auto-embeds + scores salience)
POST /recall          Retrieve memories within a token budget
POST /consolidate     Run sleep-phase consolidation (episodes → semantic facts)
POST /forget          Apply forgetting engine (update decay, prune old memories)
GET  /memory/inspect  Browse the memory store (episodic or semantic tier)
GET  /stats           Memory store statistics
GET  /health          Health check
```

---

## Quick Start

```bash
# 1. Clone and install
git clone https://github.com/your-username/mnemosyne
cd mnemosyne
pip install -r requirements.txt

# 2. Configure (or run in mock mode)
cp .env.example .env
# Edit .env with your DashScope API key, or set MOCK_MODE=1

# 3. Start the API
python main.py api

# 4. Use the CLI
python main.py cli remember "I am allergic to peanuts"
python main.py cli recall "what are my dietary restrictions" --budget 512
python main.py cli consolidate
python main.py cli forget
python main.py cli stats

# 5. Run the benchmark
python main.py bench
```

---

## Memory Olympics Benchmark

A scripted 200-turn scenario across 5 sessions tests three strategies:

| Strategy | Description |
|----------|-------------|
| **Mnemosyne** | Tiered memory + decay + Qwen rerank |
| **Full Context** | Naive: dump all memories until budget full |
| **Vanilla RAG** | Cosine similarity only, no decay/salience |

Results (mock mode — replace with live Qwen for real scores):

```bash
python main.py bench
```

Output: `bench/results/benchmark_results.png` — recall accuracy vs. token budget curves.

---

## Tests

```bash
pytest tests/ -v  # 24 tests, all pass
```

---

## License

MIT License — see [LICENSE](LICENSE)

---

*Built with Qwen Cloud (DashScope) + Alibaba Cloud for the Global AI Hackathon 2026.*
