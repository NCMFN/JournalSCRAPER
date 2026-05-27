import requests
from bs4 import BeautifulSoup
import re

urls = [
    "https://www.scimagojr.com/journalsearch.php?q=18186&tip=sid&clean=0",
    "https://www.scimagojr.com/journalsearch.php?q=18159&tip=sid&clean=0",
    "https://www.scimagojr.com/journalsearch.php?q=21100894507&tip=sid&clean=0",
    "https://www.scimagojr.com/journalsearch.php?q=12364&tip=sid&clean=0",
    "https://www.scimagojr.com/journalsearch.php?q=21101215114&tip=sid&clean=0"
]

headers = {'User-Agent': 'Mozilla/5.0'}

for url in urls:
    print(f"Scraping {url}")
    resp = requests.get(url, headers=headers)
    soup = BeautifulSoup(resp.text, 'html.parser')

    # Title
    title_elem = soup.find('h1')
    title = title_elem.text.strip() if title_elem else "Unknown"
    print(f"Journal: {title}")

    # Publisher
    pub_elem = soup.find('a', title='publisher')
    if pub_elem:
        print(f"Publisher: {pub_elem.text.strip()}")
    else:
        # fallback
        for p in soup.find_all('p'):
            if 'Publisher:' in p.text:
                print(p.text.strip())
                break

    # Subject categories and quartiles
    # Scimago puts this in a table. Let's look for "Quartiles" or "Category"
    cat_rows = []

    for div in soup.find_all('div', class_='journalgrid'):
        pass # Not easy, let's look at tables

    tables = soup.find_all('table')
    for table in tables:
        # find table headers
        headers_row = table.find('thead')
        if headers_row:
            headers_text = headers_row.text.lower()
            if 'category' in headers_text and 'year' in headers_text and 'quartile' in headers_text:
                tbody = table.find('tbody')
                for tr in tbody.find_all('tr'):
                    tds = tr.find_all('td')
                    if len(tds) >= 3:
                        cat = tds[0].text.strip()
                        year = tds[1].text.strip()
                        q = tds[2].text.strip()
                        print(f"  Cat: {cat}, Year: {year}, Q: {q}")

    print("-" * 40)
