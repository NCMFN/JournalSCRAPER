import urllib.request
import urllib.parse
from bs4 import BeautifulSoup

journals = [
    'Engineering with Computers',
    'Computers and Electrical Engineering',
    'Smart Health',
    'International Journal of Information and Management Sciences',
    'Discover Artificial Intelligence'
]

for j in journals:
    print(f'=== {j} ===')
    url = f'https://scirev.org/search/?q={urllib.parse.quote(j)}'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        html = urllib.request.urlopen(req).read()
        soup = BeautifulSoup(html, 'html.parser')
        res = soup.find('div', class_='search-result')
        if res:
            link = res.find('a')
            if link:
                j_url = 'https://scirev.org' + link['href']
                print(j_url)
                req = urllib.request.Request(j_url, headers={'User-Agent': 'Mozilla/5.0'})
                html = urllib.request.urlopen(req).read()
                soup2 = BeautifulSoup(html, 'html.parser')
                stats = soup2.find_all('div', class_='stat-value')
                # Try finding table
                tables = soup2.find_all('table')
                for t in tables:
                    if 'weeks' in t.text or 'months' in t.text:
                        print("Table stats:", " ".join(t.text.split()))
    except Exception as e:
        print(e)
