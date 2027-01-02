"""Quarterly results documents from SEC 8-K filings, for companies without a hand-set source.

Used by app.deck_collector for the companies in app/config/deck_companies_auto.yaml. For each it:
1. finds the company's CIK from the SEC ticker list (cached for a day in state/);
2. lists its 8-K filings since the start year that report results (item 2.02);
3. takes each filing's exhibits 99: a presentation, slides or supplement as the "presentation",
   the earnings release (usually exhibit 99.1) as the "release", which the collector keeps when a
   quarter has no presentation.
It also records the company's fiscal year end in <folder>/.sec.json so the deck agent can name
quarters correctly (periods_for). Companies that don't file 8-Ks (most non-US companies) are
reported as skipped, not as failures.
"""
import json
import re
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

from app.ingestion.sec_common import SEC_USER_AGENT

ROOT = Path(__file__).resolve().parents[1]
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
INDEX_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/index.json"
FILE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{name}"
CACHE = ROOT.parent / "state" / "sec_company_tickers.json"
PAUSE_SECONDS = 0.25  # well inside the SEC's 10 requests a second
HEADERS = {"User-Agent": SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"}

PRESENTATION = re.compile(r"present|slide|deck|investor|supplement|earnings[-_ ]?call|letter", re.I)
RELEASE = re.compile(r"(?:^|[^0-9])(?:ex|dex)?[-_]?99[-_.]?0?1(?:[^0-9]|$)|release|pressrel|earnings", re.I)
EXHIBIT_99 = re.compile(r"(?:ex|dex|exhibit)[-_]?99", re.I)


class NotAnSecFiler(LookupError):
    pass


def cik_map(http) -> dict:
    if CACHE.exists() and datetime.fromtimestamp(CACHE.stat().st_mtime) > datetime.now() - timedelta(days=1):
        return json.loads(CACHE.read_text())
    response = http.get(TICKERS_URL, headers=HEADERS, timeout=60)
    response.raise_for_status()
    mapping = {row["ticker"].upper(): int(row["cik_str"]) for row in response.json().values()}
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(mapping))
    return mapping


def periods_for(fiscal_year_end: Optional[str]) -> Optional[str]:
    """The deck agent's period style from the SEC's fiscal year end (MMDD), or None if unusual."""
    if not fiscal_year_end:
        return None
    month, day = int(fiscal_year_end[:2]), int(fiscal_year_end[2:])
    if month == 12 or (month == 1 and day <= 7):
        return "calendar"
    if month in (1, 2):
        return "fy_minus_1"       # years ending late January (NVIDIA, retailers)
    if month == 6 or (month == 7 and day <= 7):
        return "fy_june"
    if month == 9 or (month == 8 and day >= 25) or (month == 10 and day <= 7):
        return "fy_sept"
    return None


def classify(name: str) -> Optional[str]:
    low = name.lower()
    if not low.endswith((".pdf", ".htm", ".html")) or not EXHIBIT_99.search(low) and not PRESENTATION.search(low):
        return None
    if PRESENTATION.search(low):
        return "presentation"
    if RELEASE.search(low):
        return "release"
    # A second exhibit 99 as a PDF is usually the slides.
    return "presentation" if low.endswith(".pdf") else None


def find(ticker: str, http, start_year: int, folder: Path) -> list:
    """[(url, kind, period)] for results 8-Ks since start_year, newest first."""
    cik = cik_map(http).get(ticker.upper())
    if not cik:
        raise NotAnSecFiler(f"{ticker} is not in the SEC's ticker list")
    time.sleep(PAUSE_SECONDS)
    response = http.get(SUBMISSIONS_URL.format(cik=cik), headers=HEADERS, timeout=60)
    response.raise_for_status()
    sub = response.json()
    folder.mkdir(parents=True, exist_ok=True)
    fye = sub.get("fiscalYearEnd")
    (folder / ".sec.json").write_text(json.dumps({"cik": cik, "name": sub.get("name"), "fiscal_year_end": fye,
                                                  "periods": periods_for(fye), "checked": date.today().isoformat()}))
    recent = sub.get("filings", {}).get("recent", {})
    rows = zip(recent.get("form", []), recent.get("filingDate", []), recent.get("accessionNumber", []),
               recent.get("items", []), recent.get("reportDate", []))
    results = [(filed, acc, report) for form, filed, acc, items, report in rows
               if form == "8-K" and "2.02" in (items or "") and int(filed[:4]) >= start_year]
    if not results and not any(f == "8-K" for f in recent.get("form", [])):
        raise NotAnSecFiler(f"{ticker} files no 8-Ks (a foreign filer?)")
    found = []
    for filed, acc, report in results:
        acc_path = acc.replace("-", "")
        time.sleep(PAUSE_SECONDS)
        index = http.get(INDEX_URL.format(cik=cik, acc=acc_path), headers=HEADERS, timeout=60)
        if not index.ok:
            continue
        for item in index.json().get("directory", {}).get("item", []):
            kind = classify(item.get("name", ""))
            if kind:
                found.append((FILE_URL.format(cik=cik, acc=acc_path, name=item["name"]), kind, f"8-K filed {filed}"))
    return found
