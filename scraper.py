import urllib.request
from bs4 import BeautifulSoup
import csv
import time
import urllib.parse
import pandas as pd


def get_html(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req)  # nosec.read().decode("utf-8")


main_url = "https://noapc.com/computer-science-free-journals-scopus/"
html = get_html(main_url)
soup = BeautifulSoup(html, "html.parser")

table = soup.find("table")
rows = table.find_all("tr")[1:]  # skip header

columns = [
    "Journal Title",
    "Publisher",
    "ISSN",
    "Journal Quartile",
    "H-Index",
    "SJR",
    "Publication Language",
    "Country of Publisher",
    "Review Process",
    "Processing time",
    "APC",
    "Open Access",
]

with open("journals.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(columns)

    for row in rows:
        cols = row.find_all(["td", "th"])
        if not cols:
            continue

        link_tag = None
        for col in cols:
            if col.find("a"):
                link_tag = col.find("a")
                break

        if not link_tag:
            continue

        href = link_tag["href"]
        if href.startswith("/"):
            href = "https://noapc.com" + href
        elif not href.startswith("http"):
            href = "https://noapc.com/" + href

        fallback_issn = cols[3].text.strip()

        try:
            j_html = get_html(href)
            j_soup = BeautifulSoup(j_html, "html.parser")
            j_table = j_soup.find("table")

            row_data = {k: "" for k in columns}
            if j_table:
                for tr in j_table.find_all("tr"):
                    tds = tr.find_all(["th", "td"])
                    if len(tds) >= 2:
                        key = tds[0].text.strip()
                        val = tds[1].text.strip()
                        if key in row_data:
                            row_data[key] = val

            if not row_data["ISSN"] and fallback_issn:
                row_data["ISSN"] = fallback_issn

            writer.writerow([row_data[col] for col in columns])
        except Exception:
            pass

        time.sleep(0.5)

df = pd.read_csv("journals.csv")
df = df.fillna("")
with open("final_markdown_table.md", "w") as f:
    f.write(df.to_markdown(index=False))
