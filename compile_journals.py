import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
from urllib.parse import urljoin

MAIN_URL = "https://noapc.com/electrical-and-electronic-engineering-free-scopus-journals/"

def get_journal_list():
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    print(f"Fetching main page: {MAIN_URL}")
    r = requests.get(MAIN_URL, headers=headers)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    table = soup.find("table")
    if not table:
        print("Table not found on main page!")
        return []

    journals = []
    rows = table.find_all("tr")[1:] # Skip header
    for row in rows:
        cols = row.find_all("td")
        if len(cols) > 3:
            title_tag = cols[1].find("a")
            title = title_tag.text.strip() if title_tag else cols[1].text.strip()
            link = title_tag["href"] if title_tag else ""
            publisher = cols[2].text.strip()
            issn = cols[3].text.strip()

            journals.append({
                "Journal Title": title,
                "Publisher": publisher,
                "ISSN": issn,
                "Detail URL": link
            })

    return journals

def search_scimago(issn, title):
    # Attempt to fetch Scimago data
    # Note: Scimago has strong Cloudflare protection, so this may often fail.
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    issn_clean = issn.replace("-", "") if issn else ""
    url = f"https://www.scimagojr.com/journalsearch.php?q={issn_clean}" if issn_clean else f"https://www.scimagojr.com/journalsearch.php?q={requests.utils.quote(title)}"

    try:
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, 'html.parser')
            if "Just a moment" in soup.text or "Cloudflare" in soup.text:
                return None # Blocked

            # If search results page
            if 'journalsearch.php' in r.url and soup.find('div', class_='search_results'):
                link_tag = soup.find('a', href=lambda x: x and 'journalsearch.php?q=' in x and 'tip=sid' in x)
                if link_tag:
                    journal_url = "https://www.scimagojr.com/" + link_tag['href']
                    r = requests.get(journal_url, headers=headers, timeout=10)
                    soup = BeautifulSoup(r.text, 'html.parser')
                else:
                    return None

            h_index_div = soup.find('div', class_='hindexnumber')
            h_index = h_index_div.text if h_index_div else None

            country_a = soup.find('a', href=lambda x: x and 'countrysearch.php' in x)
            country = country_a.text if country_a else None

            sjr = None
            quartile = None
            tables = soup.find_all('table')
            for t in tables:
                th = t.find('th')
                if th and 'SJR' in th.text:
                    rows = t.find_all('tr')
                    if len(rows) > 1:
                        cols = rows[-1].find_all('td')
                        if len(cols) >= 2:
                            sjr = cols[1].text.strip()
                if th and 'Quartile' in th.text:
                    rows = t.find_all('tr')
                    if len(rows) > 1:
                        cols = rows[-1].find_all('td')
                        if len(cols) >= 2:
                            quartile = cols[1].text.strip()

            if h_index or country or sjr or quartile:
                return {
                    "Journal Quartile": quartile,
                    "H-Index": h_index,
                    "SJR": sjr,
                    "Country of Publisher": country
                }
    except Exception:
        pass
    return None

def analyze_homepage(url):
    # Attempt to fetch homepage and extract info using regex/heuristics
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code == 200:
            text = r.text.lower()
            soup = BeautifulSoup(r.text, 'html.parser')
            clean_text = soup.get_text().lower()

            result = {}
            # Peer review
            if re.search(r'double[- ]blind', clean_text):
                result["Review Process"] = "Double-blind peer review"
            elif re.search(r'single[- ]blind', clean_text):
                result["Review Process"] = "Single-blind peer review"
            elif re.search(r'open peer review', clean_text):
                result["Review Process"] = "Open peer review"
            elif "peer review" in clean_text:
                result["Review Process"] = "Peer review"

            # APC
            if re.search(r'(no article processing charge|no apc|free of charge|0 usd|without fee)', clean_text):
                result["APC"] = "0 / No APC"

            # Open Access
            if re.search(r'diamond open access', clean_text):
                result["Open Access"] = "Diamond OA"
            elif re.search(r'gold open access', clean_text):
                result["Open Access"] = "Gold OA"
            elif re.search(r'hybrid', clean_text):
                result["Open Access"] = "Hybrid OA"
            elif "open access" in clean_text:
                result["Open Access"] = "Open Access"

            return result if result else None
    except Exception:
        pass
    return None

def process_journal(journal):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    # Defaults
    result = {
        "Journal Title": journal["Journal Title"],
        "Publisher": journal["Publisher"],
        "ISSN": journal["ISSN"],
        "Journal Quartile": "Not found",
        "H-Index": "Not found",
        "SJR": "Not found",
        "Publication Language": "Not found",
        "Country of Publisher": "Not found",
        "Review Process": "Not found",
        "Processing Time": "Not found",
        "APC": "Not found",
        "Open Access": "Not found"
    }

    detail_url = journal.get("Detail URL")

    # Step 1: Extract fallback metadata and homepage URL from detail page
    homepage_url = None
    detail_data = {}
    if detail_url:
        try:
            r = requests.get(detail_url, headers=headers, timeout=10)
            if r.status_code == 200:
                soup = BeautifulSoup(r.text, "html.parser")

                table = soup.find("table", class_="table-bordered")
                if table:
                    for row in table.find_all("tr"):
                        th = row.find("th")
                        td = row.find("td")
                        if th and td:
                            key = th.text.strip().lower()
                            val = td.text.strip()
                            if "quartile" in key: detail_data["Journal Quartile"] = val
                            elif "h-index" in key: detail_data["H-Index"] = val
                            elif "sjr" in key: detail_data["SJR"] = val
                            elif "language" in key: detail_data["Publication Language"] = val
                            elif "country" in key: detail_data["Country of Publisher"] = val
                            elif "review" in key: detail_data["Review Process"] = val
                            elif "processing time" in key: detail_data["Processing Time"] = val
                            elif "apc" in key: detail_data["APC"] = val
                            elif "open access" in key: detail_data["Open Access"] = val

                website_h5 = soup.find(lambda tag: tag.name == "h5" and "Official Website" in tag.text)
                if website_h5:
                    next_p = website_h5.find_next_sibling("p")
                    if next_p and next_p.find("a"):
                        homepage_url = next_p.find("a")["href"]
        except Exception as e:
            pass

    # Step 2: Try to get data from Scimago (will likely fail due to Cloudflare, so we fallback)
    scimago_data = search_scimago(journal["ISSN"], journal["Journal Title"])
    if scimago_data:
        for k, v in scimago_data.items():
            if v:
                result[k] = v

    # Step 3: Try to parse official homepage if available
    homepage_data = None
    if homepage_url:
        homepage_data = analyze_homepage(homepage_url)
        if homepage_data:
            for k, v in homepage_data.items():
                if v:
                    result[k] = v

    # Step 4: Fallback to detail page data for missing fields
    for key in detail_data:
        if result[key] == "Not found" and detail_data[key]:
            result[key] = detail_data[key]

    # Standardize empty or Not found
    for key in result:
        if not result[key] or result[key].strip() == "":
            result[key] = "Not found"

    return result

def main():
    journals = get_journal_list()
    print(f"Found {len(journals)} journals.")

    results = []
    for i, j in enumerate(journals):
        print(f"[{i+1}/{len(journals)}] Processed: {j['Journal Title']}...")
        result = process_journal(j)
        results.append(result)
        time.sleep(1.0) # Rate limit politely

    df = pd.DataFrame(results)

    csv_file = "electrical_electronic_engineering_journals.csv"
    xlsx_file = "electrical_electronic_engineering_journals.xlsx"

    cols_order = [
        "Journal Title", "Publisher", "ISSN", "Journal Quartile",
        "H-Index", "SJR", "Publication Language", "Country of Publisher",
        "Review Process", "Processing Time", "APC", "Open Access"
    ]

    df = df[cols_order]

    df.to_csv(csv_file, index=False)
    df.to_excel(xlsx_file, index=False)

    print("\nSummary:")
    print(f"Total journals processed: {len(results)}")

    print("\nCounts of 'Not found' fields:")
    for col in df.columns:
        not_found_count = (df[col] == "Not found").sum()
        if not_found_count > 0:
            print(f"  {col}: {not_found_count}")

if __name__ == "__main__":
    main()
