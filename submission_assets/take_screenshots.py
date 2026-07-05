"""Take screenshots of the running Mnemosyne API using Playwright.

Run:
  # Start server first in another terminal: python main.py api
  python submission_assets/take_screenshots.py
"""
from __future__ import annotations
import os
import sys
import time
import subprocess
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parent.parent
OUT_DIR = ROOT / "submission_assets"
PORT = 8005

server_proc = None


def start_server():
    global server_proc
    env = os.environ.copy()
    env["MOCK_MODE"] = "1"
    env["PORT"] = str(PORT)
    env["MNEMOSYNE_DB"] = str(OUT_DIR / "screenshot_demo.db")
    server_proc = subprocess.Popen(
        [sys.executable, str(ROOT / "main.py"), "api"],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(3)  # wait for uvicorn to bind


def seed_demo_data():
    """POST some memories so the inspect endpoint looks good."""
    import urllib.request, json
    base = f"http://localhost:{PORT}"
    memories = [
        "I am allergic to peanuts — critical medical information",
        "My dog Pixel is a 4-year-old golden retriever",
        "I prefer dark mode in all IDEs",
        "My primary programming language is Rust",
        "I live in Haifa and work at a fintech startup",
        "My manager is Roni — she approved my Staff Engineer promotion",
        "Cloud budget: $100/month, approved by finance",
    ]
    for m in memories:
        data = json.dumps({"content": m, "session_id": "demo"}).encode()
        req = urllib.request.Request(
            f"{base}/remember",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=5)
    time.sleep(1)


def take_screenshots():
    base = f"http://localhost:{PORT}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 720})
        page = context.new_page()

        # Dark CSS injection for all pages
        dark_css = """
        body { background: #0d1117 !important; color: #c9d1d9 !important; }
        .swagger-ui { background: #0d1117; }
        """

        # 1. API docs (Swagger UI)
        page.goto(f"{base}/docs", wait_until="networkidle")
        page.wait_for_timeout(2000)
        page.screenshot(path=str(OUT_DIR / "api_docs.png"), full_page=False)
        print(f"  Saved: api_docs.png")

        # 2. Health endpoint
        page.goto(f"{base}/health")
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT_DIR / "api_health.png"))
        print(f"  Saved: api_health.png")

        # 3. Stats endpoint
        page.goto(f"{base}/stats")
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT_DIR / "api_stats.png"))
        print(f"  Saved: api_stats.png")

        # 4. Memory inspect (episodic)
        page.goto(f"{base}/memory/inspect?tier=episodic&limit=10")
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT_DIR / "api_inspect_episodic.png"))
        print(f"  Saved: api_inspect_episodic.png")

        # 5. Docs — expand /recall endpoint for visual demo
        page.goto(f"{base}/docs", wait_until="networkidle")
        page.wait_for_timeout(1500)
        try:
            # Try to click the /recall section
            recall_btn = page.locator("text=/recall").first
            recall_btn.click()
            page.wait_for_timeout(800)
            page.screenshot(path=str(OUT_DIR / "api_recall_expanded.png"))
            print(f"  Saved: api_recall_expanded.png")
        except Exception as e:
            print(f"  [warn] Could not expand recall: {e}")

        browser.close()


def main():
    print("[1/3] Starting API server (mock mode)...")
    start_server()
    print(f"      Server on port {PORT}")

    print("[2/3] Seeding demo memories...")
    try:
        seed_demo_data()
        print("      Seeded 7 memories")
    except Exception as e:
        print(f"      [warn] seed failed: {e}")

    print("[3/3] Taking screenshots...")
    take_screenshots()

    print("\n[DONE] Screenshots saved to submission_assets/")


def cleanup():
    global server_proc
    if server_proc:
        server_proc.terminate()


if __name__ == "__main__":
    try:
        main()
    finally:
        cleanup()
