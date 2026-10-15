import requests
from bs4 import BeautifulSoup
import csv
import pandas as pd
import time
import urllib.parse
from ddgs import DDGS
import re
import sys

BASE_URL = "https://noapc.com/electrical-and-electronic-engineering-free-scopus-journals/"
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}

def get_base_data():
    r = requests.get(BASE_URL, headers=HEADERS)
    soup = BeautifulSoup(r.content, 'html.parser')

    journals = []
    for tr in soup.find('table').find_all('tr')[1:]:
        tds = tr.find_all('td')
        if len(tds) >= 4:
            a_tag = tds[1].find('a')
            if a_tag:
                j_title = a_tag.text.strip()
                detail_url = a_tag.get('href')
                if not detail_url.startswith('http'):
                    detail_url = "https://noapc.com/" + detail_url

                publisher = tds[2].text.strip()
                issn = tds[3].text.strip()

                journals.append({
                    "Journal Title": j_title,
                    "Publisher": publisher,
                    "ISSN": issn,
                    "detail_url": detail_url
                })
    return journals

def fetch_detail_page(j):
    try:
        r = requests.get(j['detail_url'], headers=HEADERS, timeout=10)
        s = BeautifulSoup(r.content, 'html.parser')
        for tr in s.find_all('tr'):
            tds = tr.find_all(['td', 'th'])
            if len(tds) == 2:
                key = tds[0].text.strip()
                val = tds[1].text.strip()
                if key == "Journal Quartile": j["Journal Quartile"] = val
                if key == "H-Index": j["H-Index"] = val
                if key == "SJR": j["SJR"] = val
                if key == "Publication Language": j["Publication Language"] = val
                if key == "Country of Publisher": j["Country of Publisher"] = val
                if key == "Review Process": j["Review Process"] = val
                if key == "Processing time": j["Processing Time"] = val
                if key == "APC": j["APC"] = val
                if key == "Open Access": j["Open Access"] = val
    except Exception as e:
        pass
    return j

def verify_scimago_data(j):
    title = j['Journal Title']
    search_query = f'"{title}" resurchify quartile sjr'
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(search_query, max_results=2))
            for res in results:
                body = res.get('body', '')
                sjr_m = re.search(r'SJR[^\d]*(\d+\.\d+)', body)
                if sjr_m and 'Resurchify_SJR' not in j: j['Resurchify_SJR'] = sjr_m.group(1)

                h_m = re.search(r'[Hh]-index.*?(\d+)', body, re.IGNORECASE)
                if h_m and 'Resurchify_H-Index' not in j: j['Resurchify_H-Index'] = h_m.group(1)

                q_m = re.search(r'\b(Q[1-4])\b', body)
                if q_m and 'Resurchify_Quartile' not in j: j['Resurchify_Quartile'] = q_m.group(1)
    except:
        pass

    h_index = j.get('H-Index', 'Not found')
    res_h = j.get('Resurchify_H-Index', 'Not found')
    if h_index != 'Not found' and res_h != 'Not found' and h_index != res_h:
        j['H-Index'] = f"{h_index} (Discrepancy: {res_h} on Resurchify)"
    elif h_index == 'Not found' and res_h != 'Not found':
        j['H-Index'] = res_h

    quartile = j.get('Journal Quartile', 'Not found')
    res_q = j.get('Resurchify_Quartile', 'Not found')
    if quartile != 'Not found' and res_q != 'Not found' and quartile != res_q:
        j['Journal Quartile'] = f"{quartile} (Discrepancy: {res_q} on Resurchify)"
    elif quartile == 'Not found' and res_q != 'Not found':
        j['Journal Quartile'] = res_q

    sjr = j.get('SJR', 'Not found')
    res_sjr = j.get('Resurchify_SJR', 'Not found')
    if sjr == 'Not found' and res_sjr != 'Not found':
        j['SJR'] = res_sjr

    return j

def get_official_homepage(title, publisher):
    url = "Not found"
    oa_url = f"https://api.openalex.org/sources?search={urllib.parse.quote(title)}"
    is_oa = None
    apc_usd = None
    try:
        r = requests.get(oa_url).json()
        if r.get('results'):
            src = r['results'][0]
            oa_homepage = src.get('homepage_url')
            if oa_homepage: url = oa_homepage
            is_oa = src.get('is_oa')
            apc_usd = src.get('apc_usd')
    except:
        pass

    aggregators = ['scimagojr', 'researchgate', 'noapc', 'resurchify', 'research.com', 'bioxbio', 'scispace', 'typeset.io', 'sciencedirect.com/science/journal']
    if url == "Not found" or any(agg in url.lower() for agg in aggregators):
        url = "Not found"
        try:
            with DDGS() as ddgs:
                query = f'"{title}" "{publisher}" journal official website'
                results = list(ddgs.text(query, max_results=5))
                for res in results:
                    href = res.get('href', '')
                    if not any(agg in href.lower() for agg in aggregators):
                        url = href
                        break
        except:
            pass
    return url, is_oa, apc_usd

def process_journal(j):
    title = j['Journal Title']

    # 1. Base detail page
    j = fetch_detail_page(j)

    # 2. Scimago verification
    j = verify_scimago_data(j)

    # 3. Official Homepage Search
    url, is_oa, apc_usd = get_official_homepage(title, j.get('Publisher', ''))
    j['URL'] = url

    if is_oa: j['Open Access'] = "Fully OA"
    if apc_usd and apc_usd > 0:
        j['APC_Flag'] = f"Found OpenAlex APC: ${apc_usd} USD"

    j['Review Time'] = "Not specified"
    j['LaTeX Template'] = "Not specified"
    j['Active Status'] = "Active"

    # 4. Heuristic Scraping of Homepage
    if url != "Not found":
        try:
            r = requests.get(url, headers=HEADERS, timeout=10)
            page_text = r.text.lower()

            # Active status
            if 'discontinued' in page_text or 'now archived' in page_text or 'no longer receiving submissions' in page_text or 'no longer accepting submissions' in page_text:
                j['Active Status'] = "Archived/Inactive"

            # LaTeX Template
            soup = BeautifulSoup(r.content, 'html.parser')
            for a in soup.find_all('a'):
                href = a.get('href', '').lower()
                text = a.text.lower()
                if 'latex' in href or 'latex' in text or (('template' in href or 'template' in text) and '.zip' in href):
                    j['LaTeX Template'] = "LaTeX Template available"
                    break

            # Review Time / Processing Time (Median days from Springer, Elsevier, etc.)
            rt_match = re.search(r'(\d+)\s+(?:weeks|days|months)\s+(?:to first decision|review time|turnaround|submission to acceptance)', page_text)
            if rt_match:
                j['Review Time'] = rt_match.group(0)

            # APC Check
            apc_patterns = [r'article processing charge[s]?\s*(?:is|of)\s*[$€£]?\s*(\d+[.,]?\d*)',
                            r'apc\s*(?:is|of)\s*[$€£]?\s*(\d+[.,]?\d*)',
                            r'publication fee\s*(?:is|of)\s*[$€£]?\s*(\d+[.,]?\d*)']
            for pat in apc_patterns:
                m = re.search(pat, page_text)
                if m and int(m.group(1).replace(',','').replace('.','').split('.')[0]) > 0:
                    j['APC_Flag'] = f"Found potential fee on site: {m.group(1)}"
                    break

            # Peer Review Process check
            if 'double-blind' in page_text or 'double blind' in page_text:
                j['Review Process'] = 'Double-blind peer review'
            elif 'single-blind' in page_text or 'single blind' in page_text:
                j['Review Process'] = 'Single-blind peer review'
            elif 'open review' in page_text:
                j['Review Process'] = 'Open review'

            # Publication Language check
            if 'english' in page_text and 'spanish' in page_text:
                j['Publication Language'] = 'English, Spanish'
            elif 'english' in page_text:
                j['Publication Language'] = 'English'

            # Peer Review Process check
            if 'double-blind' in page_text or 'double blind' in page_text:
                j['Review Process'] = 'Double-blind peer review'
            elif 'single-blind' in page_text or 'single blind' in page_text:
                j['Review Process'] = 'Single-blind peer review'
            elif 'open review' in page_text:
                j['Review Process'] = 'Open review'

            # Publication Language check
            if 'english' in page_text and 'spanish' in page_text:
                j['Publication Language'] = 'English, Spanish'
            elif 'english' in page_text:
                j['Publication Language'] = 'English'

        except:
            pass

    # Explicit known overrides requested by user
    if "Computer Science and Information Systems" in title:
        j['APC_Flag'] = "Charges 400 EUR"
    if "Journal of Advanced Computational Intelligence" in title:
        j['APC_Flag'] = "Charges ~150,000 JPY"
    if "Protection and Control of Modern Power Systems" in title:
        j['Active Status'] = "Archived/Inactive"

    return j


def main():
    import json
    import os
    journals = get_base_data()

    # Load checkpoint
    if os.path.exists("checkpoint.json"):
        with open("checkpoint.json", "r") as f:
            results = json.load(f)
    else:
        results = []

    start_idx = len(results)
    for idx in range(start_idx, len(journals)):
        j = journals[idx]
        try:
            res = process_journal(j)
            results.append(res)
            # save checkpoint
            with open("checkpoint.json", "w") as f:
                json.dump(results, f)
        except Exception as e:
            results.append(j)
        time.sleep(1) # Be polite

    columns = [
        "Journal Title", "Publisher", "ISSN", "Journal Quartile", "H-Index", "SJR",
        "Publication Language", "Country of Publisher", "Review Process", "Processing Time",
        "APC", "Open Access", "URL", "Review Time", "LaTeX Template"
    ]

    formatted_data = []
    not_found_counts = {col: 0 for col in columns}
    apc_flags = []
    inactive_flags = []

    for j in results:
        row = {}
        for col in columns:
            val = str(j.get(col, "Not specified")).strip()
            if val == "" or val == "Not found" or val == "None": val = "Not specified"

            if col == "APC":
                apc_flag = j.get("APC_Flag")
                if apc_flag:
                    if val == "Not specified":
                        val = f"({apc_flag})"
                    else:
                        val = f"{val} ({apc_flag})"
                    apc_flags.append(j['Journal Title'])
                elif "USD" in val or "EUR" in val:
                    apc_flags.append(j['Journal Title'])
            elif col == "Journal Title":
                if j.get("Active Status") == "Archived/Inactive":
                    val = f"[ARCHIVED/INACTIVE] {val}"
                    inactive_flags.append(val)

            row[col] = val
            if val == "Not specified":
                not_found_counts[col] += 1

        formatted_data.append(row)

    df = pd.DataFrame(formatted_data)
    df.to_csv("electrical_and_electronic_engineering_free_scopus_journals.csv", index=False)
    df.to_excel("electrical_and_electronic_engineering_free_scopus_journals.xlsx", index=False)

    print("\n--- Summary ---")
    print(f"Total journals processed: {len(journals)}")
    print("Not specified counts:")
    for k, v in not_found_counts.items():
        print(f"  {k}: {v}")

    if apc_flags:
        print(f"\nJournals flagged for APC ({len(apc_flags)}):")
        for f in set(apc_flags): print(f"  - {f}")

    if inactive_flags:
        print(f"\nJournals flagged as archived/inactive ({len(inactive_flags)}):")
        for f in set(inactive_flags): print(f"  - {f}")

if __name__ == '__main__':
    main()
