import urllib.request
import urllib.parse
from bs4 import BeautifulSoup

def search(query):
    url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        html = urllib.request.urlopen(req).read()
        soup = BeautifulSoup(html, 'html.parser')
        return [a.text for a in soup.find_all('a', class_='result__snippet')]
    except:
        return []

journals = [
    'Engineering with Computers',
    'Computers and Electrical Engineering',
    'Smart Health',
    'International Journal of Information and Management Sciences',
    'Discover Artificial Intelligence'
]

for j in journals:
    print(f"=== {j} ===")
    res = search(f'"{j}" journal quartile scimago')
    for r in res[:4]: print(" -", r)
