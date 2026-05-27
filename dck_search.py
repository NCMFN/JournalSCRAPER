import urllib.request
import urllib.parse
from bs4 import BeautifulSoup
import time

def search(query):
    url = f"https://lite.duckduckgo.com/lite/"
    data = urllib.parse.urlencode({'q': query}).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; rv:102.0) Gecko/20100101 Firefox/102.0',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
        'Content-Type': 'application/x-www-form-urlencoded'
    })
    try:
        html = urllib.request.urlopen(req).read()
        soup = BeautifulSoup(html, 'html.parser')
        results = []
        for tr in soup.find_all('tr'):
            td = tr.find('td', class_='result-snippet')
            if td:
                results.append(td.text.strip())
        return results
    except Exception as e:
        return [str(e)]

queries = [
    '"Engineering with Computers" review time turnaround weeks',
    '"Engineering with Computers" scimago quartile category',
    '"Computers and Electrical Engineering" review speed "Elsevier"',
    '"Computers and Electrical Engineering" scimago quartile category',
    '"Smart Health" journal review time "Elsevier"',
    '"Smart Health" journal scimago quartile category',
    '"International Journal of Information and Management Sciences" review time',
    '"International Journal of Information and Management Sciences" scimago quartile category',
    '"Discover Artificial Intelligence" review time "Springer"',
    '"Discover Artificial Intelligence" scimago quartile category',
]

for q in queries:
    print(f"=== {q} ===")
    res = search(q)
    for r in res[:3]: print(" -", r)
    time.sleep(1)
