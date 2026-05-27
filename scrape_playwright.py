import asyncio
from playwright.async_api import async_playwright

async def main():
    urls = [
        "https://www.scimagojr.com/journalsearch.php?q=18186&tip=sid&clean=0",
        "https://www.scimagojr.com/journalsearch.php?q=18159&tip=sid&clean=0",
        "https://www.scimagojr.com/journalsearch.php?q=21100894507&tip=sid&clean=0",
        "https://www.scimagojr.com/journalsearch.php?q=12364&tip=sid&clean=0",
        "https://www.scimagojr.com/journalsearch.php?q=21101215114&tip=sid&clean=0"
    ]

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        for url in urls:
            try:
                await page.goto(url)
                # Wait for journal title
                await page.wait_for_selector('h1', timeout=5000)
                title = await page.locator('h1').inner_text()
                print(f"Journal: {title}")

                # Get publisher
                pub = await page.locator('a[title="publisher"]').inner_text()
                print(f"Publisher: {pub}")

                # Get quartiles table
                tables = await page.locator('table').all()
                for table in tables:
                    text = await table.inner_text()
                    if 'Quartile' in text and 'Category' in text:
                        print("Quartiles found:")
                        rows = await table.locator('tbody tr').all()
                        for row in rows:
                            row_text = await row.inner_text()
                            # It is tab separated
                            print("  " + row_text.replace('\t', ' | '))
                        break
            except Exception as e:
                print(f"Error on {url}: {e}")
            print("-" * 40)
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
