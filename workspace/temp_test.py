import asyncio
from playwright.async_api import async_playwright

async def run_test():
    async with async_playwright() as p:
        try:
            browser = await p.chromium.launch(headless=True)
            print("Chromium launched successfully!")
            await browser.close()
        except Exception as e:
            print(f"Failed to launch Chromium: {e}")

if __name__ == '__main__':
    asyncio.run(run_test())