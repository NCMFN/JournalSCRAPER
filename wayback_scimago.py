import urllib.request
import json
from bs4 import BeautifulSoup

journals_q = {
    'Engineering with Computers': '18186',
    'Computers and Electrical Engineering': '18159',
    'Smart Health': '21100894507',
    'International Journal of Information and Management Sciences': '12364',
    'Discover Artificial Intelligence': '21101215114'
}

for name, q in journals_q.items():
    print(f"=== {name} ===")
    url = f"https://archive.org/wayback/available?url=https://www.scimagojr.com/journalsearch.php?q={q}%26tip=sid%26clean=0"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        data = json.loads(urllib.request.urlopen(req).read())
        snapshots = data.get('archived_snapshots', {})
        if 'closest' in snapshots:
            archive_url = snapshots['closest']['url']
            print(f"Fetching archive: {archive_url}")
            # Ensure it redirects smoothly and fetching the html
            req2 = urllib.request.Request(archive_url, headers={'User-Agent': 'Mozilla/5.0'})
            html = urllib.request.urlopen(req2).read()
            soup = BeautifulSoup(html, 'html.parser')

            # Find Publisher
            pub = soup.find('a', title='publisher')
            if pub:
                print("Publisher:", pub.text)

            tables = soup.find_all('table')
            for table in tables:
                headers = table.find('thead')
                if headers and 'Category' in headers.text and 'Quartile' in headers.text:
                    tbody = table.find('tbody')
                    if tbody:
                        for tr in tbody.find_all('tr'):
                            tds = tr.find_all('td')
                            if len(tds) >= 3:
                                cat = tds[0].text.strip()
                                year = tds[1].text.strip()
                                q_val = tds[2].text.strip()
                                # We only want recent ones
                                if '2022' in year or '2023' in year or '2024' in year:
                                    print(f"  {cat} | {year} | {q_val}")
    except Exception as e:
        print(f"Error: {e}")
