import urllib.request
import urllib.parse
import json

def search_crossref(query):
    url = f'https://api.crossref.org/works?query.container-title="{urllib.parse.quote(query)}"&rows=1&select=subject'
    req = urllib.request.Request(url, headers={'User-Agent': 'mailto:test@example.com'})
    try:
        data = json.loads(urllib.request.urlopen(req).read())
        items = data['message']['items']
        if items:
            return items[0].get('subject', [])
    except:
        pass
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
    print("Subjects:", search_crossref(j))
