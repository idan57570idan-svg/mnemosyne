"""Memory Olympics benchmark — compare three strategies:

  1. Mnemosyne  — tiered memory + decay + Qwen rerank
  2. FullContext — naive: stuff all memories into context (no management)
  3. VanillaRAG  — naive: cosine similarity only, no decay/salience/rerank

Outputs:
  - bench/results/bench_results.json
  - bench/results/recall_vs_budget.png
  - bench/results/forgetting_quality.png
"""
from __future__ import annotations
import os
import sys
import json
import time
import argparse
import math
from pathlib import Path

# Run in mock mode for the benchmark unless DASHSCOPE_API_KEY set
if not os.environ.get("DASHSCOPE_API_KEY"):
    os.environ["MOCK_MODE"] = "1"

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.memory.store import MemoryStore
from src.memory.models import EpisodicMemory, MemoryStatus
from src.memory.forgetting import apply_forgetting, compute_retention
from src.memory.recall import recall as mnemosyne_recall
from src.memory import qwen_client as qwen
from bench.scenario import SCENARIO, QUIZ_TURNS, NOISE_TURNS, CONTRADICTION_TURNS, INGEST_TURNS

RESULTS_DIR = Path("bench/results")
BUDGETS = [256, 512, 1024, 2048, 4096]


def build_store(db_path: Path) -> MemoryStore:
    """Ingest all non-quiz turns into a fresh store."""
    store = MemoryStore(db_path)
    for turn in INGEST_TURNS:
        salience = qwen.score_salience(turn.text)
        embedding = qwen.embed(turn.text)
        # Simulate time passing: sessions are 24h apart
        age_hours = (5 - turn.session) * 24
        created_at = time.time() - age_hours * 3600
        # Quiz turns were accessed more recently
        last_accessed = created_at
        mem = EpisodicMemory(
            content=turn.text,
            session_id=f"session_{turn.session}",
            salience=salience,
            embedding=embedding,
            created_at=created_at,
            last_accessed=last_accessed,
        )
        mem.retention = compute_retention(mem)
        store.save_episodic(mem)
    return store


def score_recall(memories: list[dict], quiz_turn) -> float:
    """Return 1.0 if any keyword found in any recalled memory, else 0.0."""
    all_text = " ".join(m.get("content", "").lower() for m in memories)
    hits = sum(1 for kw in quiz_turn.expected_keywords if kw.lower() in all_text)
    return hits / len(quiz_turn.expected_keywords) if quiz_turn.expected_keywords else 0.0


def run_mnemosyne(store: MemoryStore, budget: int) -> tuple[float, int]:
    """Run all quiz turns with Mnemosyne recall. Return (avg_score, total_tokens)."""
    scores = []
    tokens = 0
    for qt in QUIZ_TURNS:
        result = mnemosyne_recall(qt.text, store, token_budget=budget)
        scores.append(score_recall(result.memories, qt))
        tokens += result.tokens_used
    return sum(scores) / len(scores), tokens


def run_full_context(store: MemoryStore, budget: int) -> tuple[float, int]:
    """Naive baseline: dump all active memories verbatim until budget filled."""
    all_mems = store.load_episodic(status_filter=["active", "soft_deleted", "archived"])
    scores = []
    tokens_per_query = 0

    for qt in QUIZ_TURNS:
        packed = []
        tok_used = 0
        for m in all_mems:
            cost = max(1, int(len(m.content) * 0.25))
            if tok_used + cost > budget:
                break
            packed.append({"content": m.content})
            tok_used += cost
        tokens_per_query = tok_used
        scores.append(score_recall(packed, qt))

    return sum(scores) / len(scores), tokens_per_query * len(QUIZ_TURNS)


def run_vanilla_rag(store: MemoryStore, budget: int) -> tuple[float, int]:
    """Vanilla RAG: cosine-only, no decay/salience/rerank."""
    all_mems = store.load_episodic(status_filter=["active", "soft_deleted", "archived"])
    scores = []
    total_tokens = 0

    def cosine(a, b):
        if not a or not b or len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(x * x for x in b))
        return dot / (na * nb) if na and nb else 0.0

    for qt in QUIZ_TURNS:
        qemb = qwen.embed(qt.text)
        ranked = sorted(all_mems, key=lambda m: cosine(qemb, m.embedding), reverse=True)
        packed = []
        tok_used = 0
        for m in ranked:
            cost = max(1, int(len(m.content) * 0.25))
            if tok_used + cost > budget:
                break
            packed.append({"content": m.content})
            tok_used += cost
        total_tokens += tok_used
        scores.append(score_recall(packed, qt))

    return sum(scores) / len(scores), total_tokens


def measure_forgetting_quality(store: MemoryStore) -> dict:
    """Measure whether the forgetting engine correctly handles noise and contradictions."""
    # Apply forgetting (simulate 48h passing for noisy/old memories)
    all_mems = store.load_episodic(limit=1000)
    counts = apply_forgetting(all_mems)

    # How many noise turns ended up pruned/archived vs active?
    noise_contents = {t.text.lower()[:50] for t in NOISE_TURNS}
    noise_forgotten = 0
    important_retained = 0

    for m in all_mems:
        key = m.content.lower()[:50]
        is_noise = any(n in key or key in n for n in noise_contents)
        if is_noise and m.status in (MemoryStatus.SOFT_DELETED, MemoryStatus.ARCHIVED, MemoryStatus.PRUNED):
            noise_forgotten += 1
        if not is_noise and m.salience > 0.7 and m.status == MemoryStatus.ACTIVE:
            important_retained += 1

    return {
        "noise_total": len(NOISE_TURNS),
        "noise_forgotten": noise_forgotten,
        "noise_forgotten_pct": round(noise_forgotten / max(1, len(NOISE_TURNS)) * 100, 1),
        "important_retained": important_retained,
        "forgetting_counts": counts,
    }


def plot_results(results: dict) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        budgets = results["budgets"]
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        fig.suptitle("Mnemosyne — Memory Olympics Benchmark", fontsize=14, fontweight="bold")

        # Plot 1: Recall accuracy vs token budget
        ax = axes[0]
        ax.plot(budgets, results["mnemosyne_scores"], "o-", color="#00b4d8", linewidth=2, label="Mnemosyne")
        ax.plot(budgets, results["fullcontext_scores"], "s--", color="#e63946", linewidth=2, label="Full Context (naive)")
        ax.plot(budgets, results["vanillarag_scores"], "^--", color="#f4a261", linewidth=2, label="Vanilla RAG")
        ax.set_xlabel("Token Budget")
        ax.set_ylabel("Recall Accuracy (avg over 15 quiz)")
        ax.set_title("Recall Accuracy vs. Token Budget")
        ax.legend()
        ax.set_ylim(0, 1.05)
        ax.grid(True, alpha=0.3)
        ax.set_xscale("log", base=2)

        # Plot 2: Forgetting quality
        ax2 = axes[1]
        fq = results["forgetting_quality"]
        categories = ["Noise\nForgotten", "Important\nRetained"]
        noise_pct = fq["noise_forgotten_pct"]
        important_pct = fq["important_retained"] / max(1, len(INGEST_TURNS) - len(NOISE_TURNS)) * 100
        bars = ax2.bar(categories, [noise_pct, important_pct],
                       color=["#e63946", "#2a9d8f"], width=0.4)
        ax2.set_ylabel("Percentage (%)")
        ax2.set_title("Forgetting Quality")
        ax2.set_ylim(0, 110)
        for bar, val in zip(bars, [noise_pct, important_pct]):
            ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                     f"{val:.1f}%", ha="center", fontweight="bold")
        ax2.grid(True, alpha=0.3, axis="y")

        plt.tight_layout()
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        plt.savefig(RESULTS_DIR / "benchmark_results.png", dpi=150, bbox_inches="tight")
        print(f"  Chart saved: {RESULTS_DIR / 'benchmark_results.png'}")
    except Exception as e:
        print(f"  [warn] Could not generate chart: {e}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-plot", action="store_true")
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    db_path = RESULTS_DIR / "bench.db"
    db_path.unlink(missing_ok=True)

    print("\n[Mnemosyne] Memory Olympics Benchmark")
    print(f"  Scenario: {len(INGEST_TURNS)} ingest turns, {len(QUIZ_TURNS)} quiz turns")
    print(f"  Noise turns: {len(NOISE_TURNS)}  |  Contradiction turns: {len(CONTRADICTION_TURNS)}")
    print(f"  Mock mode: {os.environ.get('MOCK_MODE','0') == '1'}\n")

    print("  Building memory store (ingesting scenario)...")
    store = build_store(db_path)
    print(f"  Stored {store.count_episodic()} episodic memories\n")

    mnemosyne_scores, fullcontext_scores, vanillarag_scores = [], [], []

    for budget in BUDGETS:
        print(f"  Budget {budget:>5} tokens:", end="  ")
        ms, mt = run_mnemosyne(store, budget)
        fc, ft = run_full_context(store, budget)
        vr, vt = run_vanilla_rag(store, budget)
        mnemosyne_scores.append(ms)
        fullcontext_scores.append(fc)
        vanillarag_scores.append(vr)
        print(f"Mnemosyne={ms:.2%}  FullContext={fc:.2%}  VanillaRAG={vr:.2%}")

    print("\n  Measuring forgetting quality...")
    fq = measure_forgetting_quality(store)
    print(f"  Noise forgotten: {fq['noise_forgotten_pct']}%  |  Important retained: {fq['important_retained']}")

    results = {
        "budgets": BUDGETS,
        "mnemosyne_scores": mnemosyne_scores,
        "fullcontext_scores": fullcontext_scores,
        "vanillarag_scores": vanillarag_scores,
        "forgetting_quality": fq,
    }

    out = RESULTS_DIR / "bench_results.json"
    out.write_text(json.dumps(results, indent=2))
    print(f"\n  Results saved: {out}")

    if not args.no_plot:
        print("  Generating charts...")
        plot_results(results)

    print("\n[SUMMARY]")
    best_mn = max(mnemosyne_scores)
    best_fc = max(fullcontext_scores)
    best_vr = max(vanillarag_scores)
    print(f"  Peak recall — Mnemosyne: {best_mn:.2%}  FullContext: {best_fc:.2%}  VanillaRAG: {best_vr:.2%}")
    budget_at_peak_mn = BUDGETS[mnemosyne_scores.index(best_mn)]
    budget_at_equiv_fc = next((b for b, s in zip(BUDGETS, fullcontext_scores) if s >= best_mn), None)
    if budget_at_equiv_fc:
        compression = budget_at_equiv_fc / budget_at_peak_mn
        print(f"  Mnemosyne matches FullContext accuracy at {compression:.1f}x lower token budget")
    print()


if __name__ == "__main__":
    main()
