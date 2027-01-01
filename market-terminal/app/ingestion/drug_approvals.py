"""New drugs approved by the FDA each year, and what big pharma spends on research to get them.

Approvals: the FDA's Compilation of CDER New Molecular Entity and New Biologic Approvals
(a CSV from 1985), and, for years it doesn't reach yet, the FDA's "Novel Drug Approvals"
page for the year. These are CDER's novel drugs: new chemical entities and new therapeutic
biologics. Vaccines and gene therapies reviewed by CBER are not included.

R&D: research and development expense from the annual reports (10-K) of the largest US-listed
drug makers, from SEC XBRL data. A fixed group, so the total is comparable year to year;
a company missing a year leaves that year's total marked incomplete rather than estimated.

R&D per approval (the group's R&D divided by all novel approvals) is a rough gauge of
Eroom's law, the observation that new drugs keep getting more expensive to find. The group
is not all of the industry and not all approvals come from it: it is a trend, not a price.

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
from app.ingestion.sec_common import fetch_company_facts

SIGNAL_NAME = "drug_approvals"
COMPILATION = "https://www.fda.gov/media/177921/download?attachment"
YEAR_PAGE = "https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-{year}"
SOURCE = "https://www.fda.gov/drugs/drug-approvals-and-databases/compilation-cder-new-molecular-entity-nme-drug-and-new-biologic-approvals"
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
FIRST_YEAR = 2000
# The largest US-listed drug makers filing 10-Ks with US GAAP R&D expense.
PHARMA = {
    "LLY": ("Eli Lilly", "0000059478"), "PFE": ("Pfizer", "0000078003"), "MRK": ("Merck & Co.", "0000310158"),
    "JNJ": ("Johnson & Johnson", "0000200406"), "ABBV": ("AbbVie", "0001551152"), "BMY": ("Bristol Myers Squibb", "0000014272"),
    "AMGN": ("Amgen", "0000318154"), "GILD": ("Gilead", "0000882095"), "REGN": ("Regeneron", "0000872589"),
    "VRTX": ("Vertex", "0000875320"),
}
RD_CONCEPTS = ("ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost")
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


def annual_rd(facts: dict) -> dict:
    """{fiscal year: R&D expense in US$} from 10-K full-year values."""
    gaap = (facts.get("facts") or {}).get("us-gaap") or {}
    out = {}
    for concept in RD_CONCEPTS:
        for v in ((gaap.get(concept) or {}).get("units") or {}).get("USD", []):
            if v.get("form") != "10-K" or v.get("fp") != "FY" or not v.get("start") or not v.get("end"):
                continue
            start, end = date.fromisoformat(v["start"]), date.fromisoformat(v["end"])
            if not 350 <= (end - start).days <= 380:
                continue
            out.setdefault(str(end.year), v["val"])  # first concept wins; later filings repeat the same year
        if out:
            break
    return out


def build(today: date, stored: Optional[dict], conn, get=requests.get, facts_for=fetch_company_facts) -> tuple:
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

    rd: dict = {}
    for ticker, (name, cik) in PHARMA.items():
        try:
            facts = facts_for(cik)
            entity = (facts.get("entityName") or "").lower()
            if name.split()[0].lower().strip(".,") not in entity:
                failures.append(f"{ticker}: CIK {cik} belongs to {facts.get('entityName')}")
                continue
            rd[ticker] = annual_rd(facts)
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{ticker} R&D: {type(exc).__name__}"[:200])
    years = sorted({y for series in rd.values() for y in series})
    group = {}
    for y in years:
        have = [t for t in PHARMA if y in rd.get(t, {})]
        group[y] = {"rd_bn": round(sum(rd[t][y] for t in have) / 1e9, 2), "companies": len(have),
                    "complete": len(have) == len(PHARMA)}
    per_approval = {y: round(group[y]["rd_bn"] / approvals[y]["total"], 2)
                    for y in group if group[y]["complete"] and approvals.get(y, {}).get("complete") and approvals[y]["total"]}
    full = sorted(y for y, v in approvals.items() if v["complete"])
    metadata = {
        "as_of": today.isoformat(),
        "approvals": dict(sorted(approvals.items())),
        "rd_by_company": {t: {"name": PHARMA[t][0], "rd_bn": {y: round(v / 1e9, 2) for y, v in sorted(s.items())}} for t, s in rd.items()},
        "rd_group": group,
        "rd_per_approval_bn": per_approval,
        "latest_full_year": full[-1] if full else None,
        "failures": failures,
        "confidence": "A",
        "notes": {
            "approvals": "CDER novel drugs: new molecular entities and new therapeutic biologics (not CBER vaccines or gene therapies)",
            "rd_group": "R&D expense of ten large US-listed drug makers, from their 10-K filings; a year missing a company is marked incomplete",
            "rd_per_approval_bn": "group R&D divided by all novel approvals that year: a trend gauge, not the cost of a drug",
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
    if not any(v["complete"] for v in metadata["rd_group"].values()):
        problems.append("no year with R&D for every company")
    if len(metadata["failures"]) > 3:
        problems.append("; ".join(metadata["failures"][:3]))
    return problems


def describe(m: dict) -> str:
    y = m["latest_full_year"]
    return f"{SIGNAL_NAME}: {m['approvals'][y]['total']} novel approvals in {y}" if y else SIGNAL_NAME


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
