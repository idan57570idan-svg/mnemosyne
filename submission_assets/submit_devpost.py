"""
Auto-fill and submit Mnemosyne on Devpost via Playwright.

Run AFTER uploading the video to YouTube:
    python submission_assets/submit_devpost.py --youtube-url "https://youtu.be/XXXX"

If no --youtube-url is given, reads from youtube_url.txt if it exists.
"""
import asyncio, sys, os, argparse
from pathlib import Path

# ─── Submission data ──────────────────────────────────────────────────────────
PROJECT_NAME = "Mnemosyne"
TAGLINE      = "Cognitive Memory Fabric for Qwen Agents — biologically-inspired, self-pruning lifelong memory"
REPO_URL     = "https://github.com/idan57570idan-svg/mnemosyne"
TRACK        = "Track 1: MemoryAgent"

INSPIRATION = (
    "Every AI agent starts each session with amnesia. Naively feeding all history into the context "
    "window is expensive and noisy. We asked: what if an agent had memory like a human brain — "
    "remembering what matters, forgetting what doesn't, and growing smarter over time?\n\n"
    "That's Mnemosyne — named after the Greek goddess of memory and mother of the Muses."
)

WHAT_IT_DOES = (
    "Mnemosyne is a production-ready, biologically-inspired memory layer for Qwen agents:\n\n"
    "• Ingest — every interaction is scored for salience by Qwen-turbo, embedded by text-embedding-v3, "
    "and stored in the episodic tier\n"
    "• Recall under budget — given a token budget, hybrid retrieval (cosine + salience + retention) "
    "plus Qwen-plus reranking surfaces the most relevant memories first\n"
    "• Consolidation (Sleep phase) — Qwen-plus clusters episodes and distills them into permanent "
    "semantic facts; QwQ reasoning resolves contradictions\n"
    "• Forgetting engine — Ebbinghaus exponential decay: retention = exp(-t / (S x salience_boost x access_boost))\n"
    "• REST API — /remember, /recall, /consolidate, /forget, /stats, /memory/inspect\n"
    "• Memory Olympics benchmark — reproducible 200-turn scenario"
)

HOW_BUILT = (
    "AI / Inference (Qwen Cloud / DashScope):\n"
    "qwen-turbo — per-turn salience scoring\n"
    "qwen-plus — consolidation, fact extraction, relevance reranking\n"
    "text-embedding-v3 — episodic and query embeddings (1536-dim)\n"
    "qwq-32b — reasoning-based contradiction resolution\n\n"
    "Alibaba Cloud Infrastructure:\n"
    "DashScope / Model Studio — Qwen API inference\n"
    "Function Compute — serverless FastAPI host\n"
    "Tair (Redis-compatible) — working memory buffer + vector search\n"
    "ApsaraDB RDS (PostgreSQL) — episodic event persistence\n\n"
    "Stack: Python 3.14 + FastAPI + LangGraph + SQLite/ApsaraDB RDS + Rich + pytest (24 tests)"
)

CHALLENGES = (
    "1. Forgetting quality in mock mode — random embeddings mean the benchmark doesn't show Mnemosyne's "
    "full advantage without live Qwen embeddings.\n"
    "2. Contradiction resolution — deciding which fact supersedes another required a reasoning model "
    "(QwQ), not just similarity.\n"
    "3. Budget-bounded packing — balancing cosine similarity, Ebbinghaus retention, and salience into "
    "a composite score without overfitting."
)

ACCOMPLISHMENTS = (
    "• 24/24 tests pass — forgetting math, store persistence, recall budget enforcement\n"
    "• Full offline mock mode — demo and tests work without any API key (MOCK_MODE=1)\n"
    "• Reproducible benchmark — one command produces identical results from seed\n"
    "• Complete Alibaba Cloud integration — DashScope, Tair, Function Compute, ApsaraDB wired"
)

WHATS_NEXT = (
    "• Multi-modal episodic memory (Qwen-VL for image embeddings)\n"
    "• Agent SDK integration — drop-in memory middleware for any LangChain/LangGraph agent\n"
    "• Memory sharing across agent instances in a multi-agent system\n"
    "• Adaptive stability: Qwen estimates the 'half-life' of each fact based on category"
)

BUILT_WITH = [
    "python", "fastapi", "langgraph", "qwen-cloud", "alibaba-cloud",
    "dashscope", "text-embedding-v3", "qwq-32b", "tair", "sqlite", "pytest", "rich"
]
# ─────────────────────────────────────────────────────────────────────────────


async def submit(youtube_url: str):
    from playwright.async_api import async_playwright

    chrome_profile = os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data")
    use_profile = os.path.exists(chrome_profile)

    async with async_playwright() as p:
        print("[*] Launching browser...")
        browser = await p.chromium.launch(headless=False, args=["--start-maximized"])
        page = await browser.new_page()

        print("[*] Opening Devpost...")
        await page.goto("https://devpost.com/software/new", wait_until="networkidle", timeout=30000)

        # Check if logged in
        if "login" in page.url or "sign_in" in page.url:
            print("\n[!] Devpost login required. Please log in in the browser, then press ENTER here...")
            input()
            await page.goto("https://devpost.com/software/new", wait_until="networkidle", timeout=30000)

        print("[*] Filling project name...")
        try:
            name_field = page.locator("input#software_name, input[name='software[name]']").first
            await name_field.wait_for(timeout=10000)
            await name_field.fill(PROJECT_NAME)
        except Exception as e:
            print(f"    [!] Name field: {e}")

        print("[*] Filling tagline...")
        try:
            tag_field = page.locator("input#software_tagline, input[name='software[tagline]']").first
            await tag_field.fill(TAGLINE)
        except Exception as e:
            print(f"    [!] Tagline: {e}")

        # Video URL
        if youtube_url:
            print(f"[*] Setting video URL: {youtube_url}")
            try:
                vid_field = page.locator(
                    "input#software_video_url, input[name='software[video_url]'], input[placeholder*='ideo']"
                ).first
                await vid_field.fill(youtube_url)
            except Exception as e:
                print(f"    [!] Video URL: {e}")

        # GitHub repo
        print("[*] Setting repo URL...")
        try:
            repo_field = page.locator(
                "input#software_repository_url, input[name='software[repository_url]'], "
                "input[placeholder*='GitHub'], input[placeholder*='repo']"
            ).first
            await repo_field.fill(REPO_URL)
        except Exception as e:
            print(f"    [!] Repo URL: {e}")

        # Save draft first
        print("[*] Saving draft...")
        try:
            save_btn = page.locator("input[value='Save'], button:has-text('Save'), button:has-text('Create')").first
            await save_btn.click(timeout=8000)
            await page.wait_for_load_state("networkidle", timeout=20000)
            print(f"    Draft URL: {page.url}")
        except Exception as e:
            print(f"    [!] Save: {e}")

        # Now fill the long-form sections (usually on the edit page)
        print("\n[*] Project page ready. Now filling long-form sections...")

        sections = {
            "Inspiration":     INSPIRATION,
            "What it does":    WHAT_IT_DOES,
            "How we built it": HOW_BUILT,
            "Challenges":      CHALLENGES,
            "Accomplishments": ACCOMPLISHMENTS,
            "What's next":     WHATS_NEXT,
        }

        for label, content in sections.items():
            try:
                # Find textarea or rich-text field by nearby label
                field = page.locator(f"textarea[placeholder*='{label[:8]}']").first
                if await field.count() == 0:
                    field = page.locator(f"[aria-label*='{label[:8]}']").first
                await field.fill(content, timeout=5000)
                print(f"    [ok] {label}")
            except Exception:
                print(f"    [--] {label} — fill manually in browser")

        # Built with tags
        print("[*] Adding Built With tags...")
        try:
            tech_input = page.locator(
                "input#software_built_with, input[placeholder*='echnology'], input[placeholder*='tech']"
            ).first
            for tech in BUILT_WITH:
                await tech_input.fill(tech)
                await page.keyboard.press("Enter")
                await page.wait_for_timeout(300)
            print("    [ok] Built With")
        except Exception as e:
            print(f"    [!] Built With: {e}")

        print("\n" + "="*60)
        print("READY FOR FINAL REVIEW")
        print("="*60)
        print("The browser is open with your submission.")
        print("Please:")
        print("  1. Review all filled fields")
        print("  2. Upload Mnemosyne_Presentation.pptx as an attachment")
        print("  3. Upload architecture.png as a gallery image")
        print("  4. Select 'Track 1: MemoryAgent' in the hackathon section")
        print("  5. Click SUBMIT")
        print("\nFiles to attach:")
        base = str(Path(__file__).parent)
        print(f"  {base}\\Mnemosyne_Presentation.pptx")
        print(f"  {base}\\architecture.png")
        print("\nPress ENTER when done to close browser...")
        input()

        await browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--youtube-url", default="", help="YouTube video URL")
    args = parser.parse_args()

    yt_url = args.youtube_url
    if not yt_url:
        url_file = Path(__file__).parent.parent / "youtube_url.txt"
        if url_file.exists():
            yt_url = url_file.read_text().strip()
            print(f"[*] Using YouTube URL from file: {yt_url}")
        else:
            yt_url = input("YouTube URL (or press ENTER to skip): ").strip()

    asyncio.run(submit(yt_url))


if __name__ == "__main__":
    main()
