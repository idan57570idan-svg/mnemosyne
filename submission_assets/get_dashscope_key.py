"""
Open Alibaba Cloud Model Studio and get your DashScope API key.
Run: python submission_assets/get_dashscope_key.py

Account: idan57570@gmail.com
"""
import asyncio, os
from pathlib import Path
from playwright.async_api import async_playwright

ENV_FILE = Path(__file__).parent.parent / ".env"


async def get_key():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, args=["--start-maximized"])
        page = await browser.new_page()

        print("[*] Opening Alibaba Cloud DashScope console...")
        # International DashScope API key page
        await page.goto(
            "https://bailian.console.aliyun.com/?tab=model#/api-key",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        await page.wait_for_timeout(2000)

        # If redirected to login
        if "login" in page.url or "signin" in page.url or "oauth" in page.url:
            print("\n[!] Login required. Please log in with:")
            print("    Email: idan57570@gmail.com")
            print("\n    After logging in, navigate to:")
            print("    https://bailian.console.aliyun.com/?tab=model#/api-key")
            print("\n    Then press ENTER here...")
            input()
            await page.goto(
                "https://bailian.console.aliyun.com/?tab=model#/api-key",
                wait_until="domcontentloaded",
                timeout=30000,
            )

        print("[*] Looking for API key or Create button...")
        await page.wait_for_timeout(3000)

        # Try to find existing key or create button
        try:
            create_btn = page.locator(
                "button:has-text('Create API Key'), button:has-text('创建API Key'), "
                "button:has-text('新建'), [class*='create']:has-text('API')"
            ).first
            if await create_btn.is_visible(timeout=5000):
                print("[*] Creating new API key...")
                await create_btn.click()
                await page.wait_for_timeout(2000)
        except Exception:
            pass

        # Try to find and copy key
        try:
            key_text = page.locator(
                "input[type='password'][value*='sk-'], "
                "span:has-text('sk-'), code:has-text('sk-'), "
                "[class*='api-key']:has-text('sk-')"
            ).first

            # Try reveal button first
            try:
                reveal = page.locator("button:has-text('Show'), button[title*='show'], [class*='eye']").first
                await reveal.click(timeout=3000)
                await page.wait_for_timeout(500)
            except Exception:
                pass

            api_key = await key_text.text_content(timeout=5000)
            if api_key and "sk-" in api_key:
                api_key = api_key.strip()
                print(f"\n{'='*60}")
                print(f"API Key found: {api_key[:12]}...{api_key[-4:]}")
                print(f"{'='*60}")
                _save_key(api_key)
                input("\nKey saved to .env! Press ENTER to close...")
                await browser.close()
                return api_key
        except Exception:
            pass

        print("\n[!] Could not auto-extract key. The browser is open.")
        print("    1. Find your API key on screen")
        print("    2. Copy it")
        print("    3. Paste it here: ", end="", flush=True)
        api_key = input().strip()

        if api_key:
            _save_key(api_key)
            print(f"[ok] Key saved to {ENV_FILE}")

        await browser.close()
        return api_key


def _save_key(api_key: str):
    env_path = ENV_FILE
    existing = ""
    if env_path.exists():
        existing = env_path.read_text(encoding="utf-8")

    lines = [l for l in existing.splitlines() if not l.startswith("DASHSCOPE_API_KEY=")]
    lines.insert(0, f"DASHSCOPE_API_KEY={api_key}")
    lines.insert(1, "DASHSCOPE_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1")

    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[ok] Saved to {env_path}")


if __name__ == "__main__":
    asyncio.run(get_key())
