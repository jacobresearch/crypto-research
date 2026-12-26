import os
import time
from datetime import date, timedelta
from pathlib import Path

import psycopg2
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

from app.ingestion.sec_common import SEC_USER_AGENT

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "investor_decks"

SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
SUBMISSIONS_PAGE_URL = "https://data.sec.gov/submissions/{name}"
ARCHIVES_BASE = "https://www.sec.gov/Archives/edgar/data/{cik_short}/{accession_nodash}"

LOOKBACK_DAYS = 730  # ~2 years

# Small delay between requests to stay well within SEC's rate limits —
# this script makes far more requests than the other SEC scripts (one
# filing-index fetch per 8-K, potentially dozens per company).
REQUEST_DELAY_SECONDS = 0.2

# 5 hyperscalers (from sec_financials.py) + 10 convergence-tracker companies
# (from convergence_financials.py) — useful for both trackers.
COMPANIES = [
    {"ticker": "MSFT", "cik": "0000789019"},
    {"ticker": "AMZN", "cik": "0001018724"},
    {"ticker": "GOOGL", "cik": "0001652044"},
    {"ticker": "META", "cik": "0001326801"},
    {"ticker": "ORCL", "cik": "0001341439"},
    {"ticker": "IBKR", "cik": "0001381197"},
    {"ticker": "SCHW", "cik": "0000316709"},
    {"ticker": "HOOD", "cik": "0001783879"},
    {"ticker": "COIN", "cik": "0001679788"},
    {"ticker": "BLSH", "cik": "0001872195"},
    {"ticker": "ETOR", "cik": "0001493318"},
    {"ticker": "BULL", "cik": "0001866364"},
    {"ticker": "PYPL", "cik": "0001633917"},
    {"ticker": "NU", "cik": "0001691493"},
    {"ticker": "GEMI", "cik": "0002055592"},
]


def sec_get(url: str):
    resp = requests.get(url, headers={"User-Agent": SEC_USER_AGENT}, timeout=30)
    resp.raise_for_status()
    time.sleep(REQUEST_DELAY_SECONDS)
    return resp


def fetch_recent_filings(cik: str, cutoff: date) -> dict:
    """Returns the submissions API's filings.recent dict, paginating back
    through filings.files until filingDate coverage reaches the cutoff."""
    data = sec_get(SUBMISSIONS_URL.format(cik=cik)).json()
    recent = {k: list(v) for k, v in data["filings"]["recent"].items()}

    def oldest_date():
        return min(recent["filingDate"]) if recent["filingDate"] else "9999-99-99"

    for page in data["filings"].get("files", []):
        if oldest_date() <= cutoff.isoformat():
            break
        page_data = sec_get(SUBMISSIONS_PAGE_URL.format(name=page["name"])).json()
        for key in recent:
            recent[key].extend(page_data.get(key, []))

    return recent


def filter_recent_8ks(recent: dict, cutoff: date) -> list:
    eight_ks = []
    for i, form in enumerate(recent["form"]):
        if form != "8-K":
            continue
        filing_date = recent["filingDate"][i]
        if filing_date < cutoff.isoformat():
            continue
        eight_ks.append(
            {
                "accessionNumber": recent["accessionNumber"][i],
                "filingDate": filing_date,
            }
        )
    return eight_ks


def resolve_doc_url(base_url: str, href: str) -> str:
    if href.startswith("/ix?doc="):
        href = href[len("/ix?doc="):]
    if href.startswith("/"):
        return f"https://www.sec.gov{href}"
    return f"{base_url}/{href}"


def find_deck_exhibits(cik_short: str, accession: str) -> list:
    """Checks one 8-K's filing index for EX-99.x or presentation-described
    exhibits. Returns all matches regardless of file type — caller decides
    what to download."""
    accession_nodash = accession.replace("-", "")
    base_url = ARCHIVES_BASE.format(cik_short=cik_short, accession_nodash=accession_nodash)
    index_url = f"{base_url}/{accession}-index.htm"

    resp = sec_get(index_url)
    soup = BeautifulSoup(resp.text, "html.parser")

    matches = []
    for table in soup.find_all("table", class_="tableFile"):
        for row in table.find_all("tr")[1:]:
            cells = row.find_all("td")
            if len(cells) < 4:
                continue
            description = cells[1].get_text(strip=True)
            doc_type = cells[3].get_text(strip=True)
            link = cells[2].find("a")
            if not link or not link.get("href"):
                continue

            # "XBRL Taxonomy Extension Presentation Linkbase" (EX-101.PRE) is an
            # unrelated internal XBRL structure file, not an investor deck —
            # exclude anything in the EX-101 (XBRL technical) series.
            is_xbrl_technical = doc_type.upper().startswith("EX-101")
            is_ex99 = doc_type.upper().startswith("EX-99")
            is_presentation = "presentation" in description.lower() and not is_xbrl_technical
            if not (is_ex99 or is_presentation):
                continue

            matches.append(
                {
                    "description": description or doc_type,
                    "url": resolve_doc_url(base_url, link["href"]),
                }
            )

    return matches


def load_existing_urls(conn) -> set:
    with conn.cursor() as cur:
        cur.execute("SELECT sec_url FROM raw_investor_decks;")
        return {row[0] for row in cur.fetchall()}


def record_deck(conn, ticker: str, filing_date: str, description: str, local_path: str, sec_url: str):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO raw_investor_decks
                (ticker, filing_date, exhibit_description, local_file_path, sec_url)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (sec_url) DO NOTHING;
            """,
            (ticker, filing_date, description, local_path, sec_url),
        )
    conn.commit()


def download_file(url: str, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    resp = sec_get(url)
    dest.write_bytes(resp.content)


def main():
    load_dotenv(ENV_PATH)
    database_url = os.environ["DATABASE_URL"]
    cutoff = date.today() - timedelta(days=LOOKBACK_DAYS)

    conn = psycopg2.connect(database_url)
    existing_urls = load_existing_urls(conn)

    summary = []
    saved_files = []

    try:
        for company in COMPANIES:
            ticker = company["ticker"]
            cik = company["cik"]
            cik_short = str(int(cik))

            recent = fetch_recent_filings(cik, cutoff)
            eight_ks = filter_recent_8ks(recent, cutoff)

            found = 0
            downloaded = 0
            skipped_other = 0

            for filing in eight_ks:
                exhibits = find_deck_exhibits(cik_short, filing["accessionNumber"])
                for exhibit in exhibits:
                    found += 1
                    url = exhibit["url"]

                    if not url.lower().endswith((".htm", ".html")):
                        skipped_other += 1
                        continue
                    if url in existing_urls:
                        continue

                    filename = url.rsplit("/", 1)[-1]
                    local_name = f"{filing['filingDate']}_{filename}"
                    local_path = DATA_DIR / ticker / local_name

                    download_file(url, local_path)
                    record_deck(
                        conn,
                        ticker,
                        filing["filingDate"],
                        exhibit["description"],
                        str(local_path),
                        url,
                    )
                    existing_urls.add(url)
                    saved_files.append(str(local_path))
                    downloaded += 1

            summary.append(
                {
                    "ticker": ticker,
                    "eight_ks_checked": len(eight_ks),
                    "exhibits_found": found,
                    "downloaded": downloaded,
                    "skipped_other": skipped_other,
                }
            )
    finally:
        conn.close()

    print("Investor deck discovery summary:")
    for s in summary:
        print(
            f"  {s['ticker']}: {s['eight_ks_checked']} 8-Ks checked, "
            f"{s['exhibits_found']} EX-99/presentation exhibits found, "
            f"{s['downloaded']} HTML files downloaded "
            f"({s['skipped_other']} matched but not HTML, skipped)"
        )

    print(f"\n{len(saved_files)} file(s) saved to disk:")
    for path in saved_files:
        print(f"  {path}")


if __name__ == "__main__":
    main()
