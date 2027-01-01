"""New drugs approved by the FDA each year.

From the FDA's Compilation of CDER New Molecular Entity and New Biologic Approvals (a CSV
from 1985), and, for years it doesn't reach yet, the FDA's "Novel Drug Approvals" page for
the year. These are CDER's novel drugs: new chemical entities and new therapeutic biologics.
Vaccines and gene therapies reviewed by CBER are not included.

The FDA's site refuses GitHub's servers, so this runs on the Mac with the corporate jobs
(pipeline/scripts/run_corporate.sh). Big pharma R&D is app.ingestion.pharma_rd, and the
website divides one by the other.

    python -m app.ingestion.drug_approvals                     # update the signal
    python -m app.ingestion.drug_approvals --preview out.json  # no database
"""
import csv
import io
import re
from datetime import date, datetime
from html import unescape
from typing import Optional

import requests

from app.ingestion.agentic import run

SIGNAL_NAME = "drug_approvals"
COMPILATION = "https://www.fda.gov/media/177921/download?attachment"
YEAR_PAGE = "https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-{year}"
SOURCE = "https://www.fda.gov/drugs/drug-approvals-and-databases/compilation-cder-new-molecular-entity-nme-drug-and-new-biologic-approvals"
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
FIRST_YEAR = 2000
DATE_FORMATS = ("%m/%d/%Y", "%Y-%m-%d", "%d-%b-%y", "%b %d, %Y", "%m/%d/%y")


def parse_date(text: str) -> Optional[date]:
    text = (text or "").strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def column(headers: list, *words) -> Optional[str]:
    for h in headers:
        low = h.lower()
        if all(w in low for w in words):
            return h
    return None


def from_compilation(content: bytes) -> dict:
    """{year: {"total", "nda", "bla"}} from the FDA's compilation CSV, whatever its exact headers."""
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    headers = reader.fieldnames or []
    when = column(headers, "approval", "date") or column(headers, "date")
    kind = column(headers, "nda", "bla") or column(headers, "application", "type") or column(headers, "bla")
    if not when:
        raise ValueError(f"no approval date column in {headers[:12]}")
    years: dict = {}
    for row in reader:
        d = parse_date(row.get(when, ""))
        if not d:
            continue
        y = years.setdefault(str(d.year), {"total": 0, "nda": 0, "bla": 0})
        y["total"] += 1
        k = (row.get(kind) or "").upper() if kind else ""
        if "BLA" in k:
            y["bla"] += 1
        elif "NDA" in k:
            y["nda"] += 1
    return years


def from_year_page(html: str, year: int) -> Optional[dict]:
    """Count the approvals listed on the FDA's novel approvals page for one year."""
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.S | re.I)
    dates = []
    for row in rows:
        cells = [unescape(re.sub(r"<[^>]+>", " ", c)).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.S | re.I)]
        for c in cells:
            d = parse_date(c.split()[0]) if c else None
            if d and d.year == year:
                dates.append(d)
                break
    if not dates:
        return None
    return {"total": len(dates), "latest": max(dates).isoformat()}


def build(today: date, stored: Optional[dict], conn, get=requests.get) -> tuple:
    failures = []
    approvals: dict = {}
    try:
        r = get(COMPILATION, headers=HEADERS, timeout=90)
        r.raise_for_status()
        approvals = {y: v for y, v in from_compilation(r.content).items() if int(y) >= FIRST_YEAR}
    except Exception as exc:  # noqa: BLE001
        failures.append(f"compilation: {type(exc).__name__}: {exc}"[:200])
        approvals = {y: v for y, v in ((stored or {}).get("approvals") or {}).items()}
    last = max((int(y) for y in approvals), default=today.year - 2)
    for year in range(last + 1, today.year + 1):
        try:
            r = get(YEAR_PAGE.format(year=year), headers=HEADERS, timeout=60)
            r.raise_for_status()
            found = from_year_page(r.text, year)
            if found:
                approvals[str(year)] = {"total": found["total"], "nda": None, "bla": None,
                                        "through": found["latest"], "from_year_page": True}
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{year} page: {type(exc).__name__}"[:200])
    for y, v in approvals.items():
        v["complete"] = int(y) < today.year

    full = sorted(y for y, v in approvals.items() if v["complete"])
    metadata = {
        "as_of": today.isoformat(),
        "approvals": dict(sorted(approvals.items())),
        "latest_full_year": full[-1] if full else None,
        "failures": failures,
        "confidence": "A",
        "notes": {
            "approvals": "CDER novel drugs: new molecular entities and new therapeutic biologics (not CBER vaccines or gene therapies)",
        },
        "source": SOURCE,
    }
    latest = metadata["latest_full_year"]
    return float(approvals[latest]["total"]) if latest else 0.0, metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    y = metadata["latest_full_year"]
    if not y:
        problems.append("no approval years read")
    elif not 15 <= metadata["approvals"][y]["total"] <= 120:
        problems.append(f"{metadata['approvals'][y]['total']} approvals in {y} looks wrong")
    if len(metadata["failures"]) > 3:
        problems.append("; ".join(metadata["failures"][:3]))
    return problems


def describe(m: dict) -> str:
    y = m["latest_full_year"]
    return f"{SIGNAL_NAME}: {m['approvals'][y]['total']} novel approvals in {y}" if y else SIGNAL_NAME


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
