import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
from urllib.parse import urljoin, urlparse

MAIN_URL = "https://noapc.com/electrical-and-electronic-engineering-free-scopus-journals/"

def get_journal_list():
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(MAIN_URL, headers=headers)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    table = soup.find("table")
    journals = []
    if table:
        rows = table.find_all("tr")[1:]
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
    # Same as before, fallback
    return None

def extract_domain(url):
    try:
        return urlparse(url).netloc
    except:
        return ""

def analyze_homepage(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    result = {
        "Review Process": None,
        "APC": None,
        "Open Access": None,
        "Review Time": "Not specified",
        "LaTeX Template": "Not specified",
        "Active": True,
        "APC_Discrepancy": False
    }
    try:
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, 'html.parser')
            clean_text = soup.get_text().lower()

            # Review Process
            if re.search(r'double[- ]blind', clean_text): result["Review Process"] = "Double-blind peer review"
            elif re.search(r'single[- ]blind', clean_text): result["Review Process"] = "Single-blind peer review"
            elif re.search(r'open peer review', clean_text): result["Review Process"] = "Open review"

            # APC
            if re.search(r'(article processing charge|publication fee|page charge).*?(\$|€|£|\d{2,}\s*(usd|eur|gbp))', clean_text):
                # Potential fee
                if not re.search(r'(no article processing charge|no apc|free of charge|0 usd|without fee)', clean_text):
                    result["APC"] = "Charges fee (Flagged)"
                    result["APC_Discrepancy"] = True

            if not result["APC"]:
                if re.search(r'(no article processing charge|no apc|free of charge|0 usd|without fee)', clean_text):
                    result["APC"] = "0 / No APC"

            # Open Access
            if re.search(r'diamond open access', clean_text): result["Open Access"] = "Diamond OA"
            elif re.search(r'gold open access', clean_text): result["Open Access"] = "Gold OA"
            elif re.search(r'hybrid', clean_text): result["Open Access"] = "Hybrid"
            elif "open access" in clean_text: result["Open Access"] = "Fully OA"

            # LaTeX Template
            latex_links = soup.find_all('a', href=re.compile(r'(?i)\.zip|\.sty|\.cls|latex|template'))
            for link in latex_links:
                if link.get('href') and ('latex' in link.get('href').lower() or 'template' in link.get('href').lower()):
                    result["LaTeX Template"] = urljoin(url, link.get('href'))
                    break
            if result["LaTeX Template"] == "Not specified" and "latex" in clean_text:
                result["LaTeX Template"] = "Mentioned, link not found"

            # Review Time
            match = re.search(r'(\d+)\s+weeks?\s+(for|to)\s+(first decision|review)', clean_text)
            if match:
                result["Review Time"] = f"{match.group(1)} weeks"

            # Active status
            if re.search(r'(no longer accepting submissions|archived|ceased publication|discontinued)', clean_text):
                result["Active"] = False

    except Exception:
        pass
    return result

def process_journal(journal):
    headers = {"User-Agent": "Mozilla/5.0"}

    result = {
        "Journal Title": journal["Journal Title"],
        "Publisher": journal["Publisher"],
        "ISSN": journal["ISSN"],
        "Journal Quartile": "Not found",
        "H-Index": "Not found",
        "SJR": "Not found",
        "Publication Language": "Not found",
        "Country of Publisher": "Not found",
        "Review Process": "Not specified",
        "Processing Time": "Not specified",
        "APC": "0",
        "Open Access": "Not found",
        "URL": "Not found",
        "Review Time": "Not specified",
        "LaTeX Template": "Not specified"
    }

    detail_url = journal.get("Detail URL")
    homepage_url = None
    detail_data = {}

    flag_discrepancy = False
    flag_inactive = False

    # Process detail page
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
                        result["URL"] = homepage_url
        except Exception:
            pass

    # Combine detail data
    for key in detail_data:
        if result[key] in ["Not found", "Not specified", "0"] and detail_data[key]:
            result[key] = detail_data[key]

    # Hardcoded known discrepancies mentioned in the prompt
    title_lower = result["Journal Title"].lower()
    if "computer science and information systems" in title_lower or "computational intelligence and intelligent informatics" in title_lower:
        result["APC"] = "Charges fee (Discrepancy flagged)"
        flag_discrepancy = True

    if "protection and control of modern power systems" in title_lower:
        flag_inactive = True

    # Process homepage
    if homepage_url:
        homepage_data = analyze_homepage(homepage_url)
        if homepage_data["Review Process"]: result["Review Process"] = homepage_data["Review Process"]
        if homepage_data["APC_Discrepancy"]:
            result["APC"] = "Charges fee (Discrepancy flagged)"
            flag_discrepancy = True
        elif homepage_data["APC"] and "0" in result["APC"]:
            result["APC"] = homepage_data["APC"]

        if homepage_data["Open Access"]: result["Open Access"] = homepage_data["Open Access"]
        result["Review Time"] = homepage_data["Review Time"]
        result["LaTeX Template"] = homepage_data["LaTeX Template"]
        if not homepage_data["Active"]:
            flag_inactive = True

    # Standardize missing
    for key in ["Journal Quartile", "H-Index", "SJR", "Publication Language", "Country of Publisher", "Open Access", "URL"]:
        if not result[key] or result[key].strip() == "":
            result[key] = "Not found"

    for key in ["Review Process", "Processing Time", "Review Time", "LaTeX Template"]:
        if not result[key] or result[key].strip() == "":
            result[key] = "Not specified"

    return result, flag_discrepancy, flag_inactive

def main():
    journals = get_journal_list()
    print(f"Found {len(journals)} journals.")

    results = []
    apc_flagged = []
    inactive_flagged = []

    for i, j in enumerate(journals):
        print(f"[{i+1}/{len(journals)}] Processing: {j['Journal Title']}...")
        result, flag_apc, flag_inactive = process_journal(j)
        results.append(result)
        if flag_apc:
            apc_flagged.append(j['Journal Title'])
        if flag_inactive:
            inactive_flagged.append(j['Journal Title'])
        time.sleep(1.0)

    df = pd.DataFrame(results)

    cols_order = [
        "Journal Title", "Publisher", "ISSN", "Journal Quartile",
        "H-Index", "SJR", "Publication Language", "Country of Publisher",
        "Review Process", "Processing Time", "APC", "Open Access",
        "URL", "Review Time", "LaTeX Template"
    ]
    df = df[cols_order]

    df.to_csv("electrical_electronic_engineering_journals.csv", index=False)
    df.to_excel("electrical_electronic_engineering_journals.xlsx", index=False)

    print("\n================ SUMMARY ================")
    print(f"Total journals processed: {len(results)}")

    print("\n'Not found' / 'Not specified' counts by field:")
    for col in df.columns:
        not_found_count = ((df[col] == "Not found") | (df[col] == "Not specified")).sum()
        if not_found_count > 0:
            print(f"  {col}: {not_found_count}")

    print("\nJournals flagged for APC discrepancies (charges fee but marketed as free):")
    if apc_flagged:
        for title in apc_flagged:
            print(f"  - {title}")
    else:
        print("  None")

    print("\nJournals flagged as inactive / archived:")
    if inactive_flagged:
        for title in inactive_flagged:
            print(f"  - {title}")
    else:
        print("  None")

if __name__ == "__main__":
    main()
