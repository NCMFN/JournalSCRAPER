import csv
import urllib.request
import zipfile
import io

url = "https://www.scimagojr.com/journalrank.php?out=xls"
# scimago usually blocks programmatic requests to the xls export if no user agent
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})

try:
    response = urllib.request.urlopen(req)
    # The file is actually a CSV with semicolon separator
    content = response.read().decode('utf-8')
    with open('scimago.csv', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Downloaded scimago.csv")
except Exception as e:
    print(f"Failed to download: {e}")
