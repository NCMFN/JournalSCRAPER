import urllib.request
import urllib.parse
import json

journals = [
    'Engineering with Computers',
    'Computers and Electrical Engineering',
    'Smart Health',
    'International Journal of Information and Management Sciences',
    'Discover Artificial Intelligence'
]

for j in journals:
    print(f'=== {j} ===')
    url = f'https://doaj.org/api/v1/search/journals/title%3A%22{urllib.parse.quote(j)}%22'
    req = urllib.request.Request(url, headers={'User-Agent': 'mailto:test@example.com'})
    try:
        data = json.loads(urllib.request.urlopen(req).read())
        results = data.get('results', [])
        if results:
            bib = results[0].get('bibjson', {})
            apc = bib.get('apc', {})
            print("Publisher:", bib.get('publisher', {}).get('name'))
            print("OA:", True)
            print("APC:", apc)
            print("Ref Time:", bib.get('publication_time_weeks'))
        else:
            print("Not in DOAJ")
    except Exception as e:
        print(e)
