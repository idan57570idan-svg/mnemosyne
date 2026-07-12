"""
Live Alibaba Cloud proof + benchmark runner.
Reads DASHSCOPE_API_KEY from .env, runs the full proof, then the benchmark.

Run:  python submission_assets/run_live_proof.py
"""
import os, sys, subprocess, time
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).parent.parent
load_dotenv(ROOT / ".env")

RESET   = "\033[0m"
GREEN   = "\033[92m"
BLUE    = "\033[94m"
YELLOW  = "\033[93m"
RED     = "\033[91m"
BOLD    = "\033[1m"
CYAN    = "\033[96m"


def banner(msg):
    print(f"\n{BOLD}{BLUE}{'='*60}{RESET}")
    print(f"{BOLD}{BLUE}  {msg}{RESET}")
    print(f"{BOLD}{BLUE}{'='*60}{RESET}\n")


def check_key():
    key = os.environ.get("DASHSCOPE_API_KEY", "")
    if not key or not key.startswith("sk-"):
        print(f"{RED}[!] DASHSCOPE_API_KEY not found in .env{RESET}")
        print(f"    Run: python submission_assets/get_dashscope_key.py")
        sys.exit(1)
    masked = key[:8] + "..." + key[-4:]
    print(f"{GREEN}[ok] DASHSCOPE_API_KEY loaded: {masked}{RESET}")
    return key


def run_step(label, cmd, env=None):
    print(f"\n{CYAN}[running]{RESET} {label}")
    start = time.time()
    result = subprocess.run(
        cmd, capture_output=True, text=True,
        cwd=str(ROOT), env={**os.environ, **(env or {})}
    )
    elapsed = time.time() - start
    if result.returncode == 0:
        print(f"{GREEN}[ok]{RESET} {label} ({elapsed:.1f}s)")
        if result.stdout.strip():
            for line in result.stdout.strip().splitlines()[-20:]:
                print(f"     {line}")
    else:
        print(f"{RED}[FAIL]{RESET} {label}")
        for line in (result.stdout + result.stderr).strip().splitlines()[-30:]:
            print(f"     {line}")
    return result.returncode == 0


def main():
    banner("Mnemosyne — Live Alibaba Cloud Proof")
    print(f"  Account: idan57570@gmail.com")
    print(f"  Region:  cn-hangzhou (international endpoint)")

    check_key()

    # ── Step 1: DashScope proof ─────────────────────────────────────────────
    banner("Step 1 / 3 — DashScope Connection Proof")
    ok1 = run_step(
        "DashScope chat + embedding test",
        [sys.executable, "alibaba_cloud_proof.py", "--test-dashscope"],
    )

    # ── Step 2: Live benchmark (no MOCK_MODE) ───────────────────────────────
    banner("Step 2 / 3 — Memory Olympics Benchmark (live Qwen embeddings)")
    print(f"{YELLOW}  Note: This uses real Qwen API — ~200 embedding calls (~$0.05){RESET}\n")
    ok2 = run_step(
        "Memory Olympics benchmark",
        [sys.executable, "main.py", "bench"],
        env={"MOCK_MODE": ""},
    )

    # ── Step 3: Stats proof ─────────────────────────────────────────────────
    banner("Step 3 / 3 — Memory Store Stats")
    ok3 = run_step(
        "Store statistics after benchmark",
        [sys.executable, "main.py", "cli", "stats"],
    )

    # ── Summary ─────────────────────────────────────────────────────────────
    banner("Proof Summary")
    checks = [
        ("DashScope connection", ok1),
        ("Live benchmark (real embeddings)", ok2),
        ("Memory store stats", ok3),
    ]
    all_ok = True
    for label, ok in checks:
        icon = f"{GREEN}[PASS]{RESET}" if ok else f"{RED}[FAIL]{RESET}"
        print(f"  {icon}  {label}")
        if not ok:
            all_ok = False

    if all_ok:
        print(f"\n{BOLD}{GREEN}All checks passed! Ready for submission.{RESET}")
        print(f"\nBenchmark chart: {ROOT}/bench/results/benchmark_results.png")
        print(f"Proof video:     screen-record this terminal output")
    else:
        print(f"\n{YELLOW}Some checks failed — see output above.{RESET}")

    print()


if __name__ == "__main__":
    main()
