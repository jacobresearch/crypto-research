"""Big pharma R&D: what the largest US-listed drug makers spend on research each year.

Research and development expense from each company's annual report (10-K), from SEC XBRL
data. The group total uses only the companies reported in every year shown, listed with it,
so it is comparable from year to year; nothing is estimated for a missing year.

The website divides this by the FDA's novel approvals (app.ingestion.drug_approvals) for
a rough gauge of Eroom's law: the rising cost of each new drug. Not every approval comes
from these companies, so it is a trend, not the cost of a drug.

    python -m app.ingestion.pharma_rd                     # update the signal
    python -m app.ingestion.pharma_rd --preview out.json  # no database
"""
from datetime import date, timedelta
from typing import Optional

from app.ingestion.agentic import run
from app.ingestion.sec_common import fetch_company_facts

SIGNAL_NAME = "pharma_rd"
SOURCE = "https://www.sec.gov/edgar/search/"
# The largest US-listed drug makers filing 10-Ks with US GAAP R&D expense.
PHARMA = {
    "LLY": ("Eli Lilly", "0000059478"), "PFE": ("Pfizer", "0000078003"), "MRK": ("Merck & Co.", "0000310158"),
    "JNJ": ("Johnson & Johnson", "0000200406"), "ABBV": ("AbbVie", "0001551152"), "BMY": ("Bristol Myers Squibb", "0000014272"),
    "AMGN": ("Amgen", "0000318154"), "GILD": ("Gilead", "0000882095"), "REGN": ("Regeneron", "0000872589"),
    "VRTX": ("Vertex", "0000875320"),
}
RD_CONCEPTS = ("ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost",
               "ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost")
FIRST_YEAR = 2012
MIN_COMPANIES = 7


def fiscal_year(end: date) -> str:
    # Years ending in the first days of January (52/53-week years) belong to the year before.
    return str((end - timedelta(days=15)).year)


def annual_rd(facts: dict) -> dict:
    """{fiscal year: R&D expense in US$} from 10-K full-year values.

    Within a concept the latest filing wins (restatements); across concepts the largest value
    wins, because some filers (Johnson & Johnson from 2021) move their main R&D line to another
    concept and leave a small item, such as acquired in-process R&D, under the usual one."""
    gaap = (facts.get("facts") or {}).get("us-gaap") or {}
    best: dict = {}
    for concept in RD_CONCEPTS:
        latest: dict = {}
        for v in ((gaap.get(concept) or {}).get("units") or {}).get("USD", []):
            if not str(v.get("form", "")).startswith("10-K") or not v.get("start") or not v.get("end"):
                continue
            start, end = date.fromisoformat(v["start"]), date.fromisoformat(v["end"])
            if not 350 <= (end - start).days <= 380:
                continue
            y = fiscal_year(end)
            if y not in latest or str(v.get("filed", "")) > latest[y][0]:
                latest[y] = (str(v.get("filed", "")), v["val"])
        for y, (_, val) in latest.items():
            best[y] = max(best.get(y, val), val)
    return best


def build(today: date, stored: Optional[dict], conn, facts_for=fetch_company_facts) -> tuple:
    rd, failures = {}, []
    for ticker, (name, cik) in PHARMA.items():
        try:
            facts = facts_for(cik)
            entity = (facts.get("entityName") or "").lower()
            if name.split()[0].lower().strip(".,") not in entity:
                failures.append(f"{ticker}: CIK {cik} belongs to {facts.get('entityName')}")
                continue
            series = {y: v for y, v in annual_rd(facts).items() if int(y) >= FIRST_YEAR}
            # A year under a third of the last believable one is a tagging change, not a real cut: left blank.
            odd, last = [], None
            for y in sorted(series):
                if last is not None and series[y] < last / 3:
                    odd.append(y)
                else:
                    last = series[y]
            for y in odd:
                series.pop(y)
            if odd:
                failures.append(f"{ticker}: R&D for {', '.join(odd)} looks mis-tagged, left blank")
            if series:
                rd[ticker] = series
            else:
                failures.append(f"{ticker}: no annual R&D tagged")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{ticker}: {type(exc).__name__}"[:120])
    years = sorted({y for s in rd.values() for y in s})
    # The longest run of recent years that at least MIN_COMPANIES report in full, and those companies.
    members, shown = [], []
    for start in years:
        span = [y for y in years if y >= start]
        have = [t for t in rd if all(y in rd[t] for y in span)]
        if len(have) >= MIN_COMPANIES:
            members, shown = have, span
            break
    group = {y: round(sum(rd[t][y] for t in members) / 1e9, 2) for y in shown}
    metadata = {
        "as_of": today.isoformat(),
        "by_company": {t: {"name": PHARMA[t][0], "rd_bn": {y: round(v / 1e9, 2) for y, v in sorted(s.items())}} for t, s in rd.items()},
        "group_members": [PHARMA[t][0] for t in members],
        "group_rd_bn": group,
        "latest_year": shown[-1] if shown else None,
        "coverage": {t: sorted(s)[0] + "-" + sorted(s)[-1] for t, s in rd.items()},
        "failures": failures,
        "confidence": "A",
        "notes": "R&D expense from 10-K filings; the group total uses only companies reported in every year shown.",
        "source": SOURCE,
    }
    return (group[shown[-1]] if shown else 0.0), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    if len(metadata["group_rd_bn"]) < 4:
        return [f"fewer than 4 comparable years ({len(metadata['group_members'])} companies); "
                f"coverage {metadata['coverage']}; {'; '.join(metadata['failures'][:3])}"]
    return []


def describe(m: dict) -> str:
    y = m["latest_year"]
    return f"{SIGNAL_NAME}: {len(m['group_members'])} companies spent ${m['group_rd_bn'][y]}B on R&D in {y}; coverage {m['coverage']}"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
