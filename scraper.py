import urllib.request
import csv
import time
import re
from bs4 import BeautifulSoup
from curl_cffi import requests as curl_requests
import requests
import json
from urllib.parse import urlparse


def get_html(url, impersonate=False):
    if impersonate:
        try:
            return curl_requests.get(url, impersonate="chrome110", timeout=15).text
        except Exception:
            return ""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        return urllib.request.urlopen(req, timeout=15)  # nosec.read().decode("utf-8")
    except Exception:
        return ""


main_url = "https://noapc.com/electrical-and-electronic-engineering-free-scopus-journals/"
print("Fetching main page:", main_url)
html = get_html(main_url)
soup = BeautifulSoup(html, "html.parser")

table = soup.find("table")
rows = table.find_all("tr")[1:]  # skip header
print(f"Found {len(rows)} journals.")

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
    "Processing Time",
    "APC",
    "Open Access",
    "URL",
    "Review Time",
    "LaTeX Template",
]

discrepancies = []
not_found_counts = {c: 0 for c in columns}

with open("journals.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(columns)

    for i, row in enumerate(rows):
        cols = row.find_all(["td", "th"])
        if len(cols) < 4:
            continue

        j_title = cols[1].text.strip()
        print(f"[{i + 1}/{len(rows)}] Processing {j_title}...")

        link_tag = None
        for col in cols:
            if col.find("a"):
                link_tag = col.find("a")
                break

        href = link_tag["href"] if link_tag else ""
        if href.startswith("/"):
            href = "https://noapc.com" + href
        elif href and not href.startswith("http"):
            href = "https://noapc.com/" + href

        row_data = {k: "Not found" for k in columns}
        row_data["Journal Title"] = j_title
        row_data["Publisher"] = cols[2].text.strip() or "Not found"
        row_data["ISSN"] = cols[3].text.strip() or "Not found"

        # parse noapc detail page
        if href:
            j_html = get_html(href)
            j_soup = BeautifulSoup(j_html, "html.parser")
            j_table = j_soup.find("table")
            if j_table:
                for tr in j_table.find_all("tr"):
                    tds = tr.find_all(["th", "td"])
                    if len(tds) >= 2:
                        key = tds[0].text.strip().lower()
                        val = tds[1].text.strip()
                        if "processing time" in key:
                            row_data["Processing Time"] = val
                        elif "apc" in key:
                            row_data["APC"] = val
                        elif "quartile" in key:
                            row_data["Journal Quartile"] = val
                        elif "h-index" in key:
                            row_data["H-Index"] = val
                        elif "sjr" in key:
                            row_data["SJR"] = val
                        elif "language" in key:
                            row_data["Publication Language"] = val
                        elif "country" in key:
                            row_data["Country of Publisher"] = val
                        elif "review process" in key:
                            row_data["Review Process"] = val
                        elif "open access" in key:
                            row_data["Open Access"] = val

        # Attempt SJR search if missing data
        issn_search = row_data["ISSN"].replace("-", "")
        if len(issn_search) >= 8 and row_data["SJR"] == "Not found":
            sjr_search_url = f"https://www.scimagojr.com/journalsearch.php?q={issn_search}"
            sjr_html = get_html(sjr_search_url, impersonate=True)
            if sjr_html and "No results" not in sjr_html:
                sjr_soup = BeautifulSoup(sjr_html, "html.parser")
                results = sjr_soup.find_all("a", href=re.compile(r"journalsearch\.php\?q=\d+&tip=sid"))
                if results:
                    sjr_page = "https://www.scimagojr.com/" + results[0]["href"]
                    sjr_html = get_html(sjr_page, impersonate=True)

                hindex_match = re.search(r"H Index:\s*<span[^>]*>(\d+)", sjr_html)
                if hindex_match and row_data["H-Index"] == "Not found":
                    row_data["H-Index"] = hindex_match.group(1)

                sjr_match = re.search(r"SJR<\/td><td[^>]*>(0\.\d+)", sjr_html)
                if sjr_match and row_data["SJR"] == "Not found":
                    row_data["SJR"] = sjr_match.group(1)

                q_match = re.search(r"(Q[1-4])", sjr_html)
                if q_match and row_data["Journal Quartile"] == "Not found":
                    row_data["Journal Quartile"] = q_match.group(1)

                country_match = re.search(r"Country:<\/b>([^<]+)", sjr_html)
                if country_match and row_data["Country of Publisher"] == "Not found":
                    row_data["Country of Publisher"] = country_match.group(1).strip()

        # basic Google Search (simulated / naive approach using DuckDuckGo HTML)
        search_url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(
            f'"{j_title}" official website journal'
        )
        ddg_html = get_html(search_url, impersonate=True)
        ddg_soup = BeautifulSoup(ddg_html, "html.parser")
        first_link = ddg_soup.find("a", class_="result__url")
        if first_link:
            homepage_url = first_link.get("href")
            if homepage_url:
                if homepage_url.startswith("//"):
                    homepage_url = "https:" + homepage_url
                row_data["URL"] = homepage_url

                try:
                    hp_html = get_html(homepage_url, impersonate=True)
                    hp_soup = BeautifulSoup(hp_html, "html.parser")
                    hp_text = hp_soup.get_text().lower()

                    if row_data["Review Process"] == "Not found":
                        if "double-blind" in hp_text or "double blind" in hp_text:
                            row_data["Review Process"] = "Double-blind peer review"
                        elif "single-blind" in hp_text or "single blind" in hp_text:
                            row_data["Review Process"] = "Single-blind peer review"
                        elif "peer review" in hp_text:
                            row_data["Review Process"] = "Peer review"

                    if row_data["Open Access"] == "Not found" or row_data["Open Access"] == "Yes":
                        if "diamond" in hp_text:
                            row_data["Open Access"] = "Diamond OA"
                        elif "gold" in hp_text:
                            row_data["Open Access"] = "Gold OA"
                        elif "cc by" in hp_text or "open access" in hp_text:
                            row_data["Open Access"] = "Fully OA"

                    if "latex" in hp_text or "template" in hp_text:
                        row_data["LaTeX Template"] = "Available on website"
                except Exception:
                    pass

        # Check APC discrepancy
        if row_data["APC"] == "No Publication Charges":
            hp_text = ""
            if row_data["URL"] != "Not found":
                try:
                    hp_text = get_html(row_data["URL"], impersonate=True).lower()
                except Exception:
                    pass
            if (
                "article processing charge" in hp_text
                and " $0" not in hp_text
                and " 0 " not in hp_text
                and "free of charge" not in hp_text
            ):
                discrepancies.append(f"{j_title}: Marked as No APC but 'article processing charge' found on homepage.")

        writer.writerow([row_data[c] for c in columns])
        for c in columns:
            if row_data[c] == "Not found" or row_data[c] == "":
                not_found_counts[c] += 1

        time.sleep(1)  # rate limit

print("\n--- Summary ---")
print(f"Total processed: {len(rows)}")
for c, count in not_found_counts.items():
    if count > 0:
        print(f"'{c}' Not found count: {count}")
if discrepancies:
    print("\nDiscrepancies Found:")
    for d in discrepancies:
        print(" -", d)
