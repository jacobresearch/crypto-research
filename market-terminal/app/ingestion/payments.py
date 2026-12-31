"""Payment volume and take rates for listed payments companies, for the Payments dashboard.

Payment volume is an operating figure companies give in their quarterly earnings
releases (exhibit 99.1 to an 8-K under Item 2.02), not in the standard SEC
financial data. For each company this import:

1. lists its earnings-release 8-Ks from EDGAR and reads each new release;
2. finds the metric's name (for example "Square GPV"), takes the nearest amount
   in billions after it and the growth rate written closest to that amount, and
   keeps the passage as evidence, with the filing's address;
3. assigns the release to the calendar quarter that ended before it was filed;
4. checks the series: where the release also states year-on-year growth, the
   growth worked out from the series must match it, allowing for how the
   figures are rounded. Both quarters of a pair that disagree are left out and
   listed under `excluded` for review. Quarter-on-quarter changes must also stay
   within sane limits, except for companies with strong seasons;
5. adds quarterly revenue from the SEC's company facts, so revenue as a share of
   volume (the take rate) can be compared across companies.

Releases already read are kept in the signal's metadata, so a daily run only
reads new filings.

Data: SEC EDGAR (https://www.sec.gov/edgar). Free; EDGAR asks for a contact address.

    python -m app.ingestion.payments                      # upsert into signals
    python -m app.ingestion.payments --preview out.json   # write a file, no database
"""
import html
import re
import time
from datetime import date, timedelta
from typing import Optional

import requests

from app.companies import cik_of
from app.ingestion.agentic import run
from app.ingestion.sec_common import SEC_USER_AGENT, fetch_company_facts

SIGNAL_NAME = "payments_volume"
QUARTERS = 12
REQUEST_PAUSE_SECONDS = 0.25
GROWTH_TOLERANCE_PP = 1.5
MAX_QOQ_RISE = 0.6
MAX_QOQ_FALL = 0.4
MIN_COMPANIES = 6

# An amount in billions: "$54.1 billion", "$7.2B", "$1.2 trillion".
AMOUNT = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s?(billion|trillion|bn|B)\b")
# A growth rate tied to a word that says so, either side of the number.
GROWTH = re.compile(
    r"(?:\+|\bup\s|increased\s(?:by\s)?|grew\s|growth\s(?:of\s)?|increase\sof\s)(\d+(?:\.\d+)?)\s?(?:%|percent)"
    r"|(\d+(?:\.\d+)?)\s?(?:%|percent)\s(?:year[- ]over[- ]year\s)?(?:increase|growth)",
    re.IGNORECASE)
# Words that mark a figure as something other than the quarter's volume.
NOT_QUARTERLY = re.compile(r"annual|full[- ]year|trailing|per active|per customer|outlook|guidance|expects?", re.IGNORECASE)
WINDOW = 220

COMPANIES = [
    {"ticker": "PYPL", "name": "PayPal", "metric": "Total payment volume",
     "kind": "Digital wallet and checkout", "keywords": [r"Total payment volume", r"\bTPV\b"]},
    {"ticker": "XYZ", "name": "Block (Square)", "metric": "Square gross payment volume",
     "kind": "Merchant acquiring", "keywords": [r"Square GPV", r"Square gross payment volume"]},
    {"ticker": "AFRM", "name": "Affirm", "metric": "Gross merchandise volume",
     "kind": "Buy now, pay later", "keywords": [r"Gross Merchandise Volume", r"\bGMV\b"]},
    {"ticker": "TOST", "name": "Toast", "metric": "Gross payment volume",
     "kind": "Restaurant payments and software", "keywords": [r"Gross Payment Volume", r"\bGPV\b"]},
    {"ticker": "MQ", "name": "Marqeta", "metric": "Total processing volume",
     "kind": "Card issuing platform", "keywords": [r"Total processing volume", r"\bTPV\b"]},
    {"ticker": "FLYW", "name": "Flywire", "metric": "Total payment volume",
     "kind": "Cross-border education and travel payments", "keywords": [r"Total Payment Volume"],
     # Education payments peak with the autumn term, so the third quarter is far above the rest.
     "seasonal": True},
    {"ticker": "PAYO", "name": "Payoneer", "metric": "Volume",
     "kind": "Cross-border business payments", "keywords": [],
     # A table of five quarters, latest last, then year-on-year growth.
     "table": r"Volume \(\$bn\)((?:\s*\$\s*\d+(?:\.\d+)?){2,8})\s*(\d+(?:\.\d+)?)%"},
    {"ticker": "RELY", "name": "Remitly", "metric": "Send volume",
     "kind": "Remittances", "keywords": [r"Send volume increased", r"send volume"]},
]

# CIKs come from the company registry (app/config/companies.yaml).
for _company in COMPANIES:
    _company["cik"] = cik_of(_company["ticker"])

REVENUE_CONCEPTS = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                    "RevenueFromContractWithCustomerIncludingAssessedTax"]


def sec_get(url: str) -> requests.Response:
    time.sleep(REQUEST_PAUSE_SECONDS)
    response = requests.get(url, headers={"User-Agent": SEC_USER_AGENT}, timeout=40)
    response.raise_for_status()
    return response


def plain(document: str) -> str:
    text = re.sub(r"<[^>]+>", " ", document)
    return re.sub(r"\s+", " ", html.unescape(text).replace("\u200b", " ")).strip()


def to_bn(number: str, unit: str) -> float:
    value = float(number.replace(",", ""))
    return value * 1000 if unit.lower() == "trillion" else value


def quarter_before(filed: date) -> str:
    """The calendar quarter that ended before a release filed on `filed`, as 2026-Q3.

    Releases come 2 to 10 weeks after the quarter ends, so step back 10 days
    first in case one is filed on the quarter's first days.
    """
    d = filed - timedelta(days=10)
    q = (d.month - 1) // 3  # quarters fully ended before d's quarter
    year = d.year if q else d.year - 1
    return f"{year}-Q{q if q else 4}"


def nearest_growth(passage: str, at: int) -> Optional[float]:
    """The growth rate whose number is closest to position `at` in `passage`."""
    best = None
    for m in GROWTH.finditer(passage):
        number = m.group(1) or m.group(2)
        distance = abs(m.start() - at)
        if best is None or distance < best[0]:
            best = (distance, float(number))
    return best[1] if best else None


def extract(company: dict, text: str) -> Optional[dict]:
    """The quarter's volume (US$ billions), stated growth and evidence passage, or None."""
    if company.get("table"):
        m = re.search(company["table"], text)
        if not m:
            return None
        values = re.findall(r"\$\s*(\d+(?:\.\d+)?)", m.group(1))
        return {"volume_usd_bn": float(values[-1]), "decimals": len(values[-1].partition(".")[2]),
                "stated_growth_pct": float(m.group(2)), "evidence": m.group(0).strip()}
    for keyword in company["keywords"]:
        for k in re.finditer(keyword, text, re.IGNORECASE):
            # "annual total processing volume" marks the figure as annual too.
            if NOT_QUARTERLY.search(text[max(0, k.start() - 30):k.start()]):
                continue
            amount = AMOUNT.search(text, k.start(), k.start() + WINDOW)
            if not amount or NOT_QUARTERLY.search(text[k.start():amount.start()]):
                continue
            number, unit = amount.group(1), amount.group(2)
            # The growth rate is usually written just after the amount ("$54.1 billion, up 7.2%").
            passage = text[k.start():amount.end() + 80]
            growth = nearest_growth(passage, amount.start() - k.start())
            return {"volume_usd_bn": to_bn(number, unit), "decimals": len(number.partition(".")[2]),
                    "stated_growth_pct": growth, "evidence": passage.strip()}
    return None


def earnings_filings(cik: str, since: date) -> list:
    """(accession, filing date) for 8-Ks under Item 2.02 since `since`, oldest first."""
    recent = sec_get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json").json()["filings"]["recent"]
    found = []
    for form, items, accession, filed in zip(recent["form"], recent["items"], recent["accessionNumber"], recent["filingDate"]):
        if form == "8-K" and "2.02" in (items or "") and date.fromisoformat(filed) >= since:
            found.append((accession, filed))
    return sorted(found, key=lambda f: f[1])


def release_text(cik: str, accession: str) -> tuple:
    """(text of exhibit 99.1, its address), or (None, None) if the filing has none."""
    folder = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}"
    index = sec_get(f"{folder}/{accession}-index.htm").text
    documents = re.findall(r'href="(/Archives/edgar/data/[^"]+)"[^<]*</a></td>\s*<td[^>]*>([^<]*)</td>', index)
    exhibits = [path for path, kind in documents if kind.strip().upper().startswith("EX-99")]
    if not exhibits:
        return None, None
    url = f"https://www.sec.gov{exhibits[0]}"
    return plain(sec_get(url).text), url


def quarterly_revenue(facts: dict) -> dict:
    """Calendar quarter (2026-Q3) to revenue in US$ billions, from the SEC's company facts.

    Uses three-month figures; the last quarter of a financial year, which
    companies report only for the year, is the year less its first three quarters.
    """
    from datetime import date as d

    gaap = facts.get("facts", {}).get("us-gaap", {})
    best = {}
    for concept in REVENUE_CONCEPTS:
        entries = (gaap.get(concept) or {}).get("units", {}).get("USD", [])
        quarters, years = {}, {}
        for e in entries:
            if "start" not in e:
                continue
            start, end = d.fromisoformat(e["start"]), d.fromisoformat(e["end"])
            days = (end - start).days
            key = f"{end.year}-Q{(end.month - 1) // 3 + 1}"
            if 80 <= days <= 100:
                quarters[key] = e["val"]
            elif 350 <= days <= 380:
                years[key] = e["val"]
        for key, total in years.items():
            if key in quarters:
                continue
            year, q = int(key[:4]), int(key[-1])
            earlier = []
            for _ in range(3):
                year, q = (year, q - 1) if q > 1 else (year - 1, 4)
                earlier.append(f"{year}-Q{q}")
            parts = [quarters.get(e) for e in earlier]
            if all(p is not None for p in parts):
                quarters[key] = total - sum(parts)
        # Total revenue is at least as large as any narrower revenue tag, so keep the largest.
        for key, value in quarters.items():
            best[key] = max(best.get(key, 0), value)
    return {k: round(v / 1e9, 4) for k, v in best.items()}


def implied_growth_range(now: dict, year_ago: dict) -> tuple:
    """Lowest and highest growth the two rounded figures allow, in %."""
    def bounds(q):
        half = 0.5 * 10 ** -q.get("decimals", 1)
        return q["volume_usd_bn"] - half, q["volume_usd_bn"] + half
    now_low, now_high = bounds(now)
    then_low, then_high = bounds(year_ago)
    return (now_low / then_high - 1) * 100, (now_high / then_low - 1) * 100


def check_quarters(company: dict, quarters: dict) -> tuple:
    """(quarters that pass, [quarters left out with the reason])."""
    bad = {}
    for key, q in quarters.items():
        year, n = key.split("-Q")
        then_key = f"{int(year) - 1}-Q{n}"
        year_ago = quarters.get(then_key)
        if not year_ago or q.get("stated_growth_pct") is None:
            continue
        low, high = implied_growth_range(q, year_ago)
        stated = q["stated_growth_pct"]
        # Releases often round growth to a whole percent, so allow GROWTH_TOLERANCE_PP either side.
        if not (low - GROWTH_TOLERANCE_PP <= stated <= high + GROWTH_TOLERANCE_PP):
            reason = (f"volume against {then_key} implies {low:.1f}% to {high:.1f}% growth; "
                      f"the release says {stated:.1f}%")
            bad[key] = reason
            bad.setdefault(then_key, f"year-ago figure for {key}, which failed: {reason}")
    if not company.get("seasonal"):
        keys = sorted(k for k in quarters if k not in bad)
        for previous, key in zip(keys, keys[1:]):
            ratio = quarters[key]["volume_usd_bn"] / quarters[previous]["volume_usd_bn"]
            if ratio > 1 + MAX_QOQ_RISE or ratio < 1 - MAX_QOQ_FALL:
                bad[key] = f"moved from {quarters[previous]['volume_usd_bn']} to {quarters[key]['volume_usd_bn']} in a quarter"
    kept = {k: q for k, q in quarters.items() if k not in bad}
    excluded = [dict(quarter=k, reason=r, volume_usd_bn=quarters[k]["volume_usd_bn"], source=quarters[k].get("source"))
                for k, r in sorted(bad.items()) if k in quarters]
    return kept, excluded


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    usable = [c for c in metadata["companies"].values() if len(c["quarters"]) >= 4]
    if len(usable) < MIN_COMPANIES:
        problems.append(f"only {len(usable)} companies with four quarters of volume")
    return problems


def build_company(company: dict, stored: Optional[dict], today: date) -> dict:
    since = date(today.year - QUARTERS // 4 - 1, today.month, 1)
    previous = stored or {}
    quarters = dict(previous.get("found", {}))
    read = set(previous.get("releases_read", []))
    unmatched = list(previous.get("unmatched", []))
    for accession, filed in earnings_filings(company["cik"], since):
        if accession in read:
            continue
        read.add(accession)
        text, url = release_text(company["cik"], accession)
        found = extract(company, text) if text else None
        if not found:
            unmatched.append({"accession": accession, "filed": filed})
            continue
        key = quarter_before(date.fromisoformat(filed))
        # A later release for the same quarter (a correction) replaces the earlier one.
        quarters[key] = dict(found, filed=filed, source=url)
    keep = sorted(quarters)[-QUARTERS:]
    quarters = {k: quarters[k] for k in keep}
    checked, excluded = check_quarters(company, quarters)
    revenue = quarterly_revenue(fetch_company_facts(f"{int(company['cik']):010d}"))
    for key, q in checked.items():
        q["revenue_usd_bn"] = revenue.get(key)
        q["take_rate_pct"] = round(revenue[key] / q["volume_usd_bn"] * 100, 3) if revenue.get(key) else None
    return {
        "name": company["name"], "metric": company["metric"], "kind": company["kind"],
        "quarters": checked, "excluded": excluded,
        # Every quarter found, checked or not, so a later run can check it again.
        "found": quarters, "releases_read": sorted(read), "unmatched": unmatched[-20:],
    }


def build(today: date, stored: Optional[dict], conn) -> tuple:
    companies = {}
    for company in COMPANIES:
        try:
            built = build_company(company, (stored or {}).get("companies", {}).get(company["ticker"]), today)
        except requests.RequestException as err:  # One company's filings failing should not stop the rest.
            print(f"  skipped {company['ticker']}: {err}")
            if stored and company["ticker"] in stored.get("companies", {}):
                companies[company["ticker"]] = stored["companies"][company["ticker"]]
            continue
        companies[company["ticker"]] = built
    latest = [c["quarters"][max(c["quarters"])]["volume_usd_bn"] for c in companies.values() if c["quarters"]]
    metadata = {
        "as_of": today.isoformat(),
        "companies": companies,
        "source": "https://www.sec.gov/edgar/search/",
    }
    return round(sum(latest), 3), metadata


def describe(m: dict) -> str:
    parts = [f"{t} {len(c['quarters'])}q" + (f" (latest {max(c['quarters'])})" if c["quarters"] else "")
             for t, c in m["companies"].items()]
    return "; ".join(parts)


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
