"""The filings archive (roadmap item 4.2): every SEC filer's reports and earnings materials.

    python -m app.run app.filings              # archive new filings for every SEC filer
    python -m app.filings --ticker PYPL        # one company

For each company in the registry with a CIK, over the last WINDOW_DAYS:
- quarterly and annual reports (10-Q, 10-K, 20-F, 40-F, and their amendments):
  the main document;
- earnings releases (8-K under Item 2.02): every exhibit 99, which is the press
  release and usually the investor presentation or financial supplement.

Files go to market-terminal/data/filings/<TICKER>/<YYYY-Qn>/<form>_<accession>_<file>,
the quarter being the period a report covers, or for an earnings release the
quarter that ended before it was filed. Each file gets one row in documents
(kind filing) with its form, accession number, period, size and SHA-256, so a
changed document shows up as a new version. Earnings-release text is stored in
the row for the guidance work in roadmap item 4.3; reports stay as files.

Runs on the Mac mini: the archive lives on its disk. Each run only fetches new filings.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

from app import companies, documents
from app.ingestion.investor_decks import fetch_recent_filings, resolve_doc_url, sec_get

KIND = "filing"
ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "data/filings"
WINDOW_DAYS = 2 * 365 + 31
REPORT_FORMS = {"10-Q", "10-K", "20-F", "40-F", "10-Q/A", "10-K/A", "20-F/A"}
MAX_TEXT_CHARS = 300000


def quarter_of(day: date) -> str:
    return f"{day.year}-Q{(day.month - 1) // 3 + 1}"


def quarter_before(filed: date) -> str:
    """The calendar quarter that ended before an earnings release filed on `filed`."""
    d = filed - timedelta(days=10)
    q = (d.month - 1) // 3
    return f"{d.year}-Q{q}" if q else f"{d.year - 1}-Q4"


def wanted(recent: dict, cutoff: date) -> list:
    """Filings to archive from EDGAR's submissions list: reports and earnings-release 8-Ks."""
    found = []
    for i, form in enumerate(recent["form"]):
        filed = recent["filingDate"][i]
        if filed < cutoff.isoformat():
            continue
        items = recent.get("items", [""] * len(recent["form"]))[i] or ""
        if form in REPORT_FORMS:
            period = recent["reportDate"][i] or filed
            found.append({"form": form, "accession": recent["accessionNumber"][i], "filed": filed,
                          "period": quarter_of(date.fromisoformat(period)), "primary": recent["primaryDocument"][i]})
        elif form == "8-K" and "2.02" in items:
            found.append({"form": "8-K", "accession": recent["accessionNumber"][i], "filed": filed,
                          "period": quarter_before(date.fromisoformat(filed)), "primary": None})
    return found


def exhibits(cik: str, accession: str) -> list:
    """(type, description, url) of each exhibit 99 in a filing's index."""
    from bs4 import BeautifulSoup

    base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}"
    soup = BeautifulSoup(sec_get(f"{base}/{accession}-index.htm").text, "html.parser")
    found = []
    for table in soup.find_all("table", class_="tableFile"):
        for row in table.find_all("tr")[1:]:
            cells = row.find_all("td")
            if len(cells) < 4:
                continue
            kind = cells[3].get_text(strip=True).upper()
            link = cells[2].find("a")
            if kind.startswith("EX-99") and link and link.get("href"):
                found.append((kind, cells[1].get_text(strip=True) or kind, resolve_doc_url(base, link["href"])))
    return found


def safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name)[:120]


def save(url: str, folder: Path, prefix: str) -> tuple:
    """Downloads `url` into `folder`. Returns (path, bytes, sha256, content)."""
    content = sec_get(url).content
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{prefix}_{safe_name(url.rsplit('/', 1)[-1])}"
    path.write_bytes(content)
    return path, len(content), hashlib.sha256(content).hexdigest(), content


def plain_text(content: bytes, url: str) -> Optional[str]:
    if not url.lower().endswith((".htm", ".html", ".txt")):
        return None
    from app.ingestion.payments import plain
    return plain(content.decode("utf-8", errors="replace"))[:MAX_TEXT_CHARS]


def known_urls(conn, ticker: str) -> set:
    with conn.cursor() as cur:
        cur.execute("SELECT url FROM documents WHERE kind = %s AND metadata->>'ticker' = %s;", (KIND, ticker))
        return {r[0] for r in cur.fetchall()}


def record(conn, company: dict, filing: dict, url: str, description: str, exhibit: Optional[str],
           saved: tuple, text: Optional[str]) -> None:
    path, size, sha, _ = saved
    title = f"{company['name']} {filing['form']} {filing['period']}" + (f": {description}" if exhibit else "")
    meta = {"ticker": company["ticker"], "cik": company["cik"], "form": filing["form"], "accession": filing["accession"],
            "period": filing["period"], "exhibit": exhibit, "description": description,
            "local_path": str(path.relative_to(ROOT)), "bytes": size, "sha256": sha}
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO documents (kind, source, title, url, media_url, published_at, dedupe_key, categories, text, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (dedupe_key) DO NOTHING;
        """, (KIND, company["ticker"], title, url, url, filing["filed"], documents.dedupe_key(KIND, url), company["categories"],
              text, json.dumps(meta)))
    conn.commit()


def archive_company(conn, company: dict, cutoff: date) -> dict:
    counts = {"reports": 0, "exhibits": 0}
    have = known_urls(conn, company["ticker"])
    base = f"https://www.sec.gov/Archives/edgar/data/{int(company['cik'])}"
    for filing in wanted(fetch_recent_filings(company["cik"], cutoff), cutoff):
        folder = ARCHIVE / company["ticker"] / filing["period"]
        prefix = f"{filing['form'].replace('/', '')}_{filing['accession']}"
        if filing["primary"]:
            url = f"{base}/{filing['accession'].replace('-', '')}/{filing['primary']}"
            if url in have:
                continue
            saved = save(url, folder, prefix)
            record(conn, company, filing, url, filing["form"], None, saved, None)
            counts["reports"] += 1
        else:
            for kind, description, url in exhibits(company["cik"], filing["accession"]):
                if url in have:
                    continue
                saved = save(url, folder, prefix)
                record(conn, company, filing, url, description, kind, saved, plain_text(saved[3], url))
                counts["exhibits"] += 1
    return counts


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--ticker")
    args = parser.parse_args(argv)

    cutoff = date.today() - timedelta(days=WINDOW_DAYS)
    filers = [c for c in companies.load() if c["cik"] and (not args.ticker or c["ticker"] == args.ticker)]
    conn = connect()
    totals, failed = {"reports": 0, "exhibits": 0}, []
    try:
        documents.ensure_schema(conn)
        for company in filers:
            try:
                counts = archive_company(conn, company, cutoff)
            except Exception as exc:  # noqa: BLE001 - one company failing must not stop the rest
                conn.rollback()
                failed.append(company["ticker"])
                print(f"Warning: {company['ticker']}: {exc}", file=sys.stderr)
                continue
            for k in totals:
                totals[k] += counts[k]
            if counts["reports"] or counts["exhibits"]:
                print(f"{company['ticker']}: {counts['reports']} reports, {counts['exhibits']} earnings exhibits")
    finally:
        conn.close()
    print(f"Done: {totals['reports']} reports and {totals['exhibits']} earnings exhibits archived; "
          f"{len(failed)} companies failed{': ' + ', '.join(failed) if failed else ''}.")
    if failed and len(failed) == len(filers):
        sys.exit(1)


if __name__ == "__main__":
    main()
