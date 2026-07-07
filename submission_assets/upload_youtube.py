"""
Upload Mnemosyne_Demo.mp4 to YouTube via Playwright.
Uses your existing Chrome login session — no API keys needed.

Run: python submission_assets/upload_youtube.py
"""
import asyncio, os, time
from pathlib import Path
from playwright.async_api import async_playwright

VIDEO = str(Path(__file__).parent / "Mnemosyne_Demo.mp4")
TITLE = "Mnemosyne — Cognitive Memory Fabric for Qwen Agents | Hackathon Demo"
DESC  = (
    "Mnemosyne gives any Qwen agent a lifelong, self-pruning memory — biologically "
    "inspired (Ebbinghaus forgetting curve), production-ready, and proven with a "
    "reproducible benchmark.\n\n"
    "Built for the Global AI Hackathon with Qwen Cloud 2026 — Track 1: MemoryAgent.\n\n"
    "GitHub: https://github.com/idan57570idan-svg/mnemosyne\n\n"
    "Stack: Python · FastAPI · LangGraph · Qwen Cloud (DashScope) · Alibaba Cloud"
)
TAGS  = "AI,memory agent,Qwen,Alibaba Cloud,LangGraph,FastAPI,hackathon,machine learning"


async def upload():
    # Try to reuse Chrome profile so you're already logged in
    chrome_profile = os.path.expandvars(
        r"%LOCALAPPDATA%\Google\Chrome\User Data"
    )
    use_profile = os.path.exists(chrome_profile)

    async with async_playwright() as p:
        # Always use fresh browser — Chrome profile may already be running
        print("[*] Launching browser (log into Google/YouTube when prompted)...")
        browser = await p.chromium.launch(headless=False, args=["--start-maximized"])
        page = await browser.new_page()

        print("[*] Navigating to YouTube Studio upload...")
        await page.goto("https://studio.youtube.com")
        await page.wait_for_load_state("networkidle", timeout=30000)

        # Click CREATE button
        try:
            create_btn = page.locator("ytcp-button#create-icon, [aria-label='Create'], #create-icon")
            await create_btn.first.click(timeout=10000)
            await page.wait_for_timeout(1000)

            upload_opt = page.locator("tp-yt-paper-item:has-text('Upload videos'), [test-id='upload-beta-menu-item']")
            await upload_opt.first.click(timeout=8000)
        except Exception:
            # Try direct upload URL
            await page.goto("https://studio.youtube.com/channel/upload")
            await page.wait_for_load_state("networkidle", timeout=20000)

        print(f"[*] Selecting video file: {VIDEO}")
        await page.wait_for_timeout(2000)

        # Find the file input
        file_input = page.locator("input[type='file']")
        await file_input.set_input_files(VIDEO)

        print("[*] Waiting for upload to start...")
        await page.wait_for_timeout(4000)

        # Fill title
        print("[*] Filling title...")
        title_field = page.locator("#textbox[aria-label='Add a title that describes your video']").first
        try:
            await title_field.wait_for(timeout=20000)
            await title_field.triple_click()
            await title_field.fill(TITLE)
        except Exception as e:
            print(f"    [!] Title fill failed: {e} — fill manually")

        # Fill description
        print("[*] Filling description...")
        desc_field = page.locator("#textbox[aria-label='Tell viewers about your video']").first
        try:
            await desc_field.wait_for(timeout=10000)
            await desc_field.click()
            await desc_field.fill(DESC)
        except Exception as e:
            print(f"    [!] Description fill failed: {e}")

        # Select "Not made for kids"
        try:
            not_kids = page.locator("tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']")
            await not_kids.click(timeout=5000)
        except Exception:
            pass

        # Click NEXT three times (Details → Video elements → Checks → Visibility)
        for step in ["Details", "Video elements", "Checks"]:
            print(f"[*] Next: {step}...")
            try:
                next_btn = page.locator("ytcp-button#next-button")
                await next_btn.click(timeout=8000)
                await page.wait_for_timeout(2000)
            except Exception as e:
                print(f"    [!] {step} next failed: {e}")

        # Set visibility to Public
        print("[*] Setting visibility to Public...")
        try:
            public_radio = page.locator("tp-yt-paper-radio-button[name='PUBLIC']")
            await public_radio.click(timeout=8000)
            await page.wait_for_timeout(1000)
        except Exception as e:
            print(f"    [!] Public radio failed: {e}")

        # Click SAVE / PUBLISH
        print("[*] Clicking Publish...")
        try:
            save_btn = page.locator("ytcp-button#done-button")
            await save_btn.click(timeout=8000)
            await page.wait_for_timeout(5000)
        except Exception as e:
            print(f"    [!] Publish click failed: {e}")

        # Try to grab the video URL
        print("[*] Grabbing video URL...")
        try:
            link = page.locator("a[href*='youtu.be'], a[href*='youtube.com/watch']")
            url  = await link.first.get_attribute("href", timeout=10000)
            print(f"\n{'='*50}")
            print(f"SUCCESS! YouTube URL: {url}")
            print(f"{'='*50}")
            with open("youtube_url.txt", "w") as f:
                f.write(url)
        except Exception:
            print("\n[!] Could not auto-grab URL — look at the browser for the video link.")

        print("\n[*] Done. Press ENTER to close browser.")
        input()

        await browser.close()


asyncio.run(upload())
