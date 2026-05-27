import urllib.request
import urllib.parse
from bs4 import BeautifulSoup
import re

def search(query):
    url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
    try:
        html = urllib.request.urlopen(req).read()
        soup = BeautifulSoup(html, 'html.parser')
        results = []
        for a in soup.find_all('a', class_='result__snippet'):
            results.append(a.text)
        return results
    except Exception as e:
        return [str(e)]

journals = [
    'Engineering with Computers',
    'Computers and Electrical Engineering',
    'Smart Health',
    'International Journal of Information and Management Sciences',
    'Discover Artificial Intelligence'
]

for j in journals:
    print(f"=== {j} ===")
    print("Publisher/APC info:")
    res = search(f"{j} journal APC open access fees publisher")
    for r in res[:3]: print(" -", r)
    print("Review time:")
    res = search(f"{j} journal review time weeks turnaround")
    for r in res[:3]: print(" -", r)
    print("Scopus quartile:")
    res = search(f"{j} journal scimago scopus quartile q1 q2 q3 q4 category")
    for r in res[:3]: print(" -", r)
    print()
