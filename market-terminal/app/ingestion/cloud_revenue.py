"""AWS and Google Cloud revenue, each quarter, from the two companies' earnings releases.

Reads the releases the nightly filings job keeps on this Mac (no model is used)
and writes one signal, cloud_revenue, whose latest row holds every quarter:

    AWS            AWS segment net sales, from Amazon's table of the last six quarters
    Google Cloud   Google Cloud segment revenues, from Alphabet's segment results

Every release repeats earlier quarters, so each figure is checked against the
others. If two releases disagree nothing is stored: the company has probably
recast its segments, and someone should decide how to treat the break.
Quarters already stored are kept when their release is no longer on this Mac.

Microsoft and Oracle are left out: Microsoft publishes Azure's growth but no
quarterly dollar figure, and Oracle's fiscal quarters end a month earlier.

    python -m app.ingestion.cloud_revenue
    python -m app.ingestion.cloud_revenue --preview out.json   # write a file, no database
"""
import re
from datetime import date
from pathlib import Path
from typing import Optional

from app.ingestion import agentic
from app.space_decks import extract

SIGNAL_NAME = "cloud_revenue"
DATA = Path(__file__).resolve().parents[2] / "data"
EDGAR = "https://www.sec.gov/edgar/search/"
COMPANIES = {
    "AMZN": {"name": "AWS", "cik": 1018724, "file": re.compile(r"amzn-\d{8}xex991\.htm$")},
    "GOOGL": {"name": "Google Cloud", "cik": 1652044, "file": re.compile(r"googexhibit991q\d20\d\d\.htm$")},
}
ENDS = ("03-31", "06-30", "09-30", "12-31")
MONTH_DAYS = ("March 31", "June 30", "September 30", "December 31")
# Amazon reports Q4 by early February, so a healthy latest quarter is never much older than this.
MAX_AGE_DAYS = 140

AMAZON = re.compile(
    r"((?:Q[1-4] 20\d\d ){6})Y/Y.*?AWS Segment: Net sales ((?:\$ ?[\d,]+ ){6})(\(?\d+\)?) ?%")
ALPHABET = re.compile(
    r"Quarter Ended (March 31|June 30|September 30|December 31), (20\d\d) (20\d\d)(?: \(recast\))? "
    r"Revenues: Google Services \$ ([\d,]+) \$ ([\d,]+) Google Cloud ([\d,]+) ([\d,]+) "
    r"Other Bets ([\d,]+) ([\d,]+) Hedging gains \(losses\) (\(?[\d,]+\)?) (\(?[\d,]+\)?) "
    r"Total revenues \$ ([\d,]+) \$ ([\d,]+)")


def number(text: str) -> int:
    value = int(re.sub(r"[^\d]", "", text))
    return -value if text.startswith("(") else value


def year_before(quarter: str) -> str:
    return f"{int(quarter[:4]) - 1}{quarter[4:]}"


def growth(quarters: dict, quarter: str) -> Optional[float]:
    before = quarters.get(year_before(quarter))
    return (quarters[quarter] / before - 1) * 100 if before else None


def amazon(text: str) -> dict:
    """{quarter end: US$ millions} for the six quarters in one Amazon release."""
    m = AMAZON.search(text)
    if not m:
        raise ValueError("AWS net sales table not found")
    labels = re.findall(r"Q(\d) (\d{4})", m[1])
    order = [int(y) * 4 + int(q) for q, y in labels]
    if order != list(range(order[0], order[0] + 6)):
        raise ValueError(f"quarters are not consecutive: {m[1].strip()}")
    values = [number(v) for v in re.findall(r"[\d,]+", m[2])]
    quarters = {f"{y}-{ENDS[int(q) - 1]}": v for (q, y), v in zip(labels, values)}
    latest = max(quarters)
    if abs(growth(quarters, latest) - number(m[3])) > 0.6:
        raise ValueError(f"growth works out at {growth(quarters, latest):.1f}%, Amazon states {m[3]}%")
    return quarters


def alphabet(text: str) -> dict:
    """{quarter end: US$ millions} for the quarter reported and the one a year before."""
    m = ALPHABET.search(text)
    if not m:
        raise ValueError("Google Cloud segment table not found")
    if int(m[3]) != int(m[2]) + 1:
        raise ValueError(f"expected consecutive years, found {m[2]} and {m[3]}")
    quarters = {}
    for column in (0, 1):
        services, cloud, bets, hedging, total = (number(m[i + column]) for i in (4, 6, 8, 10, 12))
        if abs(services + cloud + bets + hedging - total) > 2:
            raise ValueError("segments do not sum to total revenues")
        quarters[f"{m[2 + column]}-{ENDS[MONTH_DAYS.index(m[1])]}"] = cloud
    return quarters


PARSERS = {"AMZN": amazon, "GOOGL": alphabet}


def releases(ticker: str, data: Path = DATA) -> list:
    """This company's earnings releases on this Mac, from the archive and the nightly filings."""
    found = [*(data / "investor_decks" / ticker).glob("*.htm"), *(data / "filings" / ticker).glob("*/8-K_*.htm")]
    return sorted(p for p in found if COMPANIES[ticker]["file"].search(p.name))


def release_url(ticker: str, path: Path) -> Optional[str]:
    """The release on sec.gov; only the nightly filings carry an accession number."""
    m = re.match(r"8-K_(\d{10}-\d\d-\d{6})_(.+)$", path.name)
    return f"https://www.sec.gov/Archives/edgar/data/{COMPANIES[ticker]['cik']}/{m[1].replace('-', '')}/{m[2]}" if m else None


def collect(ticker: str, texts: list, stored: Optional[dict] = None) -> tuple:
    """`texts` is [(file name, url, text)]. Returns ({quarter: value}, latest release url, problems)."""
    quarters, problems = dict(stored or {}), []
    newest, url = "", None
    for name, link, text in texts:
        try:
            read = PARSERS[ticker](text)
        except ValueError as exc:
            problems.append(f"{name}: {exc}")
            continue
        for quarter, value in read.items():
            if quarters.setdefault(quarter, value) != value:
                problems.append(f"{name}: {quarter} is {value:,}, but {quarters[quarter]:,} elsewhere (recast?)")
        latest = max(read)
        if latest > newest or (latest == newest and link):
            newest, url = latest, link
    return dict(sorted(quarters.items())), url, problems


def build_metadata(today: date, stored: Optional[dict], texts: dict) -> dict:
    companies, problems = {}, []
    for ticker, info in COMPANIES.items():
        old = (stored or {}).get("companies", {}).get(ticker, {})
        quarters, url, found = collect(ticker, texts[ticker], old.get("quarters"))
        problems += found
        companies[ticker] = {"name": info["name"], "quarters": quarters, "release": url or old.get("release") or EDGAR}
    shared = set.intersection(*(set(c["quarters"]) for c in companies.values()))
    return {
        "as_of": today.isoformat(),
        "companies": companies,
        "latest_quarter": max(shared) if shared else None,
        "unit": "US$ millions per quarter",
        "source": EDGAR,
        "problems": problems,
    }


def find_problems(m: dict, stored: Optional[dict] = None, today: Optional[date] = None) -> list:
    problems = list(m["problems"])
    for c in m["companies"].values():
        quarters = sorted(c["quarters"])
        if not quarters:
            problems.append(f"no {c['name']} quarters found")
            continue
        order = [int(q[:4]) * 4 + int(q[5:7]) // 3 for q in quarters]
        if order != list(range(order[0], order[-1] + 1)):
            problems.append(f"{c['name']} has a missing quarter between {quarters[0]} and {quarters[-1]}")
        age = ((today or date.today()) - date.fromisoformat(quarters[-1])).days
        if age > MAX_AGE_DAYS:
            problems.append(f"{c['name']} stops at {quarters[-1]}, {age} days ago: a newer release was not found")
    if not m["latest_quarter"]:
        problems.append("no quarter with both companies")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    texts = {t: [(p.name, release_url(t, p), extract(p)) for p in releases(t)] for t in COMPANIES}
    metadata = build_metadata(today, stored, texts)
    latest = metadata["latest_quarter"]
    value = sum(c["quarters"][latest] for c in metadata["companies"].values()) / 1000 if latest else 0
    return value, metadata


def describe(m: dict) -> str:
    q = m["latest_quarter"]
    return f"{q} " + ", ".join(
        f"{c['name']} ${c['quarters'][q] / 1000:.1f}B ({growth(c['quarters'], q):+.0f}%)" for c in m["companies"].values()
    ) + f"; {len(m['companies']['AMZN']['quarters'])} and {len(m['companies']['GOOGL']['quarters'])} quarters"


if __name__ == "__main__":
    agentic.run(SIGNAL_NAME, build, find_problems, describe)
