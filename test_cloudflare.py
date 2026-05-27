import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto("https://www.scimagojr.com/journalsearch.php?q=18186&tip=sid&clean=0")
        await page.wait_for_timeout(5000)
        content = await page.content()
        with open("page.html", "w") as f:
            f.write(content)
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
