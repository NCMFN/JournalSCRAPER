import urllib.request
import urllib.parse
from bs4 import BeautifulSoup
import time

def search(query):
    url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
    try:
        html = urllib.request.urlopen(req).read()
        soup = BeautifulSoup(html, 'html.parser')
        return [a.text for a in soup.find_all('a', class_='result__snippet')]
    except:
        return []

print(search('"Smart Health" journal scimago quartile'))
print(search('"International Journal of Information and Management Sciences" scimago quartile'))
print(search('"Discover Artificial Intelligence" scimago quartile'))
print(search('"Smart Health" journal "review time"'))
print(search('"International Journal of Information and Management Sciences" "review time"'))
print(search('"Discover Artificial Intelligence" "review time"'))
