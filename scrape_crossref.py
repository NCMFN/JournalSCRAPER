import urllib.request
import urllib.parse
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

journals = [
    'Engineering with Computers',
    'Computers and Electrical Engineering',
    'Smart Health',
    'International Journal of Information and Management Sciences',
    'Discover Artificial Intelligence'
]

results = []
for j in journals:
    url = f'https://api.crossref.org/journals?query={urllib.parse.quote(j)}'
    req = urllib.request.Request(url, headers={'User-Agent': 'mailto:test@example.com'})
    try:
        data = json.loads(urllib.request.urlopen(req, context=ctx).read())
        items = data['message']['items']
        if items:
            publisher = items[0].get('publisher', 'Unknown')
            results.append((j, publisher))
        else:
            results.append((j, 'Unknown'))
    except Exception as e:
        print(f"Error on {j}: {e}")
        results.append((j, 'Unknown'))

print(results)
