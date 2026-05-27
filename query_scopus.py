import urllib.request
import urllib.parse
import json

# Using crossref to find more about the subjects to infer quartiles
journals = [
    'Engineering with Computers',
    'Computers and Electrical Engineering',
    'Smart Health',
    'International Journal of Information and Management Sciences',
    'Discover Artificial Intelligence'
]

for j in journals:
    print(f"=== {j} ===")
    url = f"https://api.crossref.org/journals?query={urllib.parse.quote(j)}"
    req = urllib.request.Request(url, headers={'User-Agent': 'mailto:test@example.com'})
    try:
        data = json.loads(urllib.request.urlopen(req).read())
        items = data['message']['items']
        if items:
            subjects = items[0].get('subjects', [])
            print("Crossref Subjects:", subjects)
    except Exception as e:
        print(e)
