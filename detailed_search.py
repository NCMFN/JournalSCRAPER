import urllib.request
import urllib.parse
from bs4 import BeautifulSoup

def search(query):
    url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
    try:
        html = urllib.request.urlopen(req).read()
        soup = BeautifulSoup(html, 'html.parser')
        return [a.text for a in soup.find_all('a', class_='result__snippet')]
    except:
        return []

queries = [
    '"Engineering with Computers" review time turnaround weeks',
    '"Engineering with Computers" scimago quartile category',
    '"Computers and Electrical Engineering" review speed "Elsevier"',
    '"Computers and Electrical Engineering" scimago quartile category',
    '"Smart Health" journal review time "Elsevier"',
    '"Smart Health" journal scimago quartile category',
    '"International Journal of Information and Management Sciences" review time',
    '"International Journal of Information and Management Sciences" scimago quartile category',
    '"International Journal of Information and Management Sciences" APC open access',
    '"Discover Artificial Intelligence" review time "Springer"',
    '"Discover Artificial Intelligence" scimago quartile category',
]

for q in queries:
    print(f"=== {q} ===")
    res = search(q)
    for r in res[:3]: print(" -", r)
