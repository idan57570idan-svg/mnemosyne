"""Alibaba Cloud services integration proof.

Demonstrates use of Alibaba Cloud services and APIs:
  - DashScope (Model Studio / Bailian): Qwen model inference + embeddings
  - Tair (Redis-compatible): working memory buffer + vector search
  - ApsaraDB RDS: episodic event persistence (standard PostgreSQL)
  - Function Compute: serverless host (see deploy/fc_handler.py)

Run:
  python alibaba_cloud_proof.py --test-dashscope
  python alibaba_cloud_proof.py --all
"""
from __future__ import annotations
import os, sys, argparse, json, time
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

# ANSI colors
R = "\033[0m"; G = "\033[92m"; B = "\033[94m"; Y = "\033[93m"; C = "\033[96m"; BOLD = "\033[1m"

def _ok(msg):  print(f"{G}[OK]{R}  {msg}")
def _fail(msg): print(f"\033[91m[FAIL]{R} {msg}")
def _info(msg): print(f"{B}[--]{R}  {msg}")
def _hdr(msg):  print(f"\n{BOLD}{C}{'─'*55}{R}\n{BOLD}{C}  {msg}{R}\n{BOLD}{C}{'─'*55}{R}")


# ── DashScope (Qwen Cloud model inference) ────────────────────────────────

def test_dashscope():
    """Call Qwen via DashScope OpenAI-compatible endpoint."""
    _hdr("Alibaba Cloud DashScope — Qwen Model API")

    from openai import OpenAI

    api_key = os.environ.get("DASHSCOPE_API_KEY", "")
    if not api_key:
        _fail("DASHSCOPE_API_KEY not set — run: python submission_assets/get_dashscope_key.py")
        return False

    masked = api_key[:8] + "..." + api_key[-4:]
    _info(f"API key: {masked}")
    _info(f"Endpoint: https://dashscope-intl.aliyuncs.com/compatible-mode/v1")

    client = OpenAI(
        api_key=api_key,
        base_url=os.environ.get(
            "DASHSCOPE_BASE_URL",
            "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        ),
    )

    # Test 1: Chat completion (qwen-turbo)
    _info("Calling qwen-turbo (salience scoring model)...")
    t0 = time.time()
    resp = client.chat.completions.create(
        model=os.environ.get("QWEN_FAST_MODEL", "qwen-turbo"),
        messages=[
            {"role": "system", "content": "You are a memory salience scorer for Mnemosyne."},
            {"role": "user",   "content": "Score the salience of: 'I am allergic to peanuts'. Respond: HIGH or LOW"},
        ],
        max_tokens=20,
    )
    reply = resp.choices[0].message.content.strip()
    _ok(f"qwen-turbo chat  ({time.time()-t0:.2f}s)  →  {reply}")

    # Test 2: Embedding (text-embedding-v3)
    _info("Calling text-embedding-v3 (1536-dim episodic embeddings)...")
    t0 = time.time()
    emb_resp = client.embeddings.create(
        model=os.environ.get("QWEN_EMBED_MODEL", "text-embedding-v3"),
        input="Mnemosyne cognitive memory fabric for Qwen agents",
        dimensions=1536,
    )
    emb = emb_resp.data[0].embedding
    norm = sum(x*x for x in emb) ** 0.5
    _ok(f"text-embedding-v3 ({time.time()-t0:.2f}s)  dim={len(emb)}  |v|={norm:.4f}")

    # Test 3: Consolidation (qwen-plus)
    _info("Calling qwen-plus (consolidation + fact extraction model)...")
    t0 = time.time()
    resp2 = client.chat.completions.create(
        model=os.environ.get("QWEN_MID_MODEL", "qwen-plus"),
        messages=[
            {"role": "system", "content": "Extract a key fact. Format: FACT|<one sentence>"},
            {"role": "user",   "content": "Episode: User mentioned they prefer dark mode. User said light theme hurts their eyes."},
        ],
        max_tokens=60,
    )
    fact = resp2.choices[0].message.content.strip()
    _ok(f"qwen-plus consolidation ({time.time()-t0:.2f}s)  →  {fact}")

    print()
    _ok("Alibaba Cloud DashScope — ALL TESTS PASSED")
    print(f"   {G}DashScope endpoint:  https://dashscope-intl.aliyuncs.com/compatible-mode/v1{R}")
    print(f"   {G}Models verified:     qwen-turbo, qwen-plus, text-embedding-v3{R}")
    return True


# ── Tair / Redis vector store ─────────────────────────────────────────────

def test_tair():
    """Connect to Tair (Redis-compatible) and perform a basic write/read."""
    _hdr("Alibaba Cloud Tair — Redis-compatible Working Memory")

    try:
        import redis
    except ImportError:
        _fail("redis-py not installed — run: pip install redis")
        return False

    tair_url = os.environ.get("TAIR_URL", "")
    if not tair_url:
        _fail("TAIR_URL not set in .env — provision a Tair instance at console.alibabacloud.com")
        return False

    try:
        r = redis.from_url(tair_url, socket_connect_timeout=5)
        r.ping()
    except Exception as e:
        _fail(f"Could not connect to {tair_url}: {e}")
        return False

    key = "mnemosyne:working:proof_test"
    payload = json.dumps({"content": "allergy peanuts", "salience": 0.95, "tier": "working"})
    r.setex(key, 300, payload)
    loaded = json.loads(r.get(key))
    assert loaded["salience"] == 0.95
    r.delete(key)

    _ok(f"Connected to Tair at {tair_url}")
    _ok("write / read / delete cycle — OK")
    _ok("Alibaba Cloud Tair — ALL TESTS PASSED")
    return True


# ── Function Compute endpoint check ──────────────────────────────────────

def test_function_compute():
    """Check that the deployed Function Compute endpoint is reachable."""
    _hdr("Alibaba Cloud Function Compute — Serverless API Host")

    import urllib.request
    fc_url = os.environ.get("FC_URL", "")
    if not fc_url:
        _fail("FC_URL not set — deploy first: see deploy/deploy_instructions.md")
        return False

    try:
        with urllib.request.urlopen(f"{fc_url}/health", timeout=8) as resp:
            body = json.loads(resp.read())
        _ok(f"Health check: {body}")
        _ok("Alibaba Cloud Function Compute — REACHABLE")
        return True
    except Exception as e:
        _fail(f"Function Compute unreachable: {e}")
        return False


# ── Entry point ───────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Alibaba Cloud integration proof for Mnemosyne")
    parser.add_argument("--test-dashscope", action="store_true", help="Test DashScope API")
    parser.add_argument("--test-tair",      action="store_true", help="Test Tair Redis")
    parser.add_argument("--test-fc",        action="store_true", help="Test Function Compute")
    parser.add_argument("--all",            action="store_true", help="Run all tests")
    args = parser.parse_args()

    print(f"\n{BOLD}Mnemosyne — Alibaba Cloud Integration Proof{R}")
    print(f"Account: idan57570@gmail.com | Coupon: 501018831480969 ($40 USD)\n")

    results = {}
    if args.all or args.test_dashscope:
        results["DashScope"] = test_dashscope()
    if args.all or args.test_tair:
        results["Tair"] = test_tair()
    if args.all or args.test_fc:
        results["FunctionCompute"] = test_function_compute()

    if results:
        _hdr("Summary")
        passed = sum(1 for v in results.values() if v)
        total  = len(results)
        for svc, ok in results.items():
            print(f"  {'✓' if ok else '✗'}  {svc}")
        print(f"\n  {passed}/{total} Alibaba Cloud services verified")
        if passed == total:
            print(f"\n  {G}{BOLD}All checks PASSED — Alibaba Cloud integration complete!{R}")


if __name__ == "__main__":
    main()
