"""NIH research grants: how much the largest funder of early biology research pays out.

From USAspending.gov (the US Treasury's public record of federal spending): grant
obligations by the National Institutes of Health, by federal fiscal year (October to
September), from the Department of Health and Human Services' sub-agency list. Obligations are money committed to grants, the best public
measure of what reaches laboratories. The fiscal year under way is marked incomplete and
is never compared with a full year.

Class A: the government's own spending records. Free, no key.

    python -m app.ingestion.nih_funding                     # update the signal
    python -m app.ingestion.nih_funding --preview out.json  # no database
"""
from datetime import date
from typing import Optional

import requests

from app.ingestion.agentic import run

SIGNAL_NAME = "nih_funding"
# HHS (toptier code 075) broken down by sub-agency. The search endpoint returned zeros for NIH
# from January 2027, whichever agency filter was used; this list gives the same totals.
API = "https://api.usaspending.gov/api/v2/agency/075/sub_agency/"
SOURCE = "https://www.usaspending.gov/agency/department-of-health-and-human-services"
FIRST_FY = 2017  # the sub-agency list is built from transaction data, which starts here
GRANTS = "[02,03,04,05]"  # block, formula, project and cooperative-agreement grants
# NIH grants have run at roughly US$25-45B a year; far outside that is a broken query, not news.
PLAUSIBLE_BN = (10, 90)


def fiscal_year(d: date) -> int:
    return d.year + 1 if d.month >= 10 else d.year


def nih_obligations(fy: int, get=requests.get) -> Optional[float]:
    """NIH grant obligations in US$ for one fiscal year, or None if NIH isn't listed."""
    page = 1
    while True:
        r = get(API, params={"fiscal_year": fy, "agency_type": "awarding", "award_type_codes": GRANTS,
                             "limit": 100, "page": page}, timeout=90)
        r.raise_for_status()
        body = r.json()
        for row in body.get("results") or []:
            if row.get("abbreviation") == "NIH" or row.get("name") == "National Institutes of Health":
                return float(row.get("total_obligations") or 0)
        if not (body.get("page_metadata") or {}).get("hasNext"):
            return None
        page += 1


def build(today: date, stored: Optional[dict], conn, get=requests.get) -> tuple:
    current = fiscal_year(today)
    yearly = {}
    for fy in range(FIRST_FY, current + 1):
        try:
            v = nih_obligations(fy, get)
        except requests.HTTPError:
            if fy < current:
                raise
            v = None  # USAspending refuses the fiscal year under way early on (400 in January 2027)
        if v:
            yearly[str(fy)] = {"obligations_bn": round(v / 1e9, 3), "complete": fy < current}
    full = [y for y, v in sorted(yearly.items()) if v["complete"]]
    latest = full[-1] if full else None
    metadata = {
        "as_of": today.isoformat(),
        "yearly": yearly,
        "monthly": {},
        "latest_full_year": latest,
        "current_fy": str(current),
        "current_fy_months": (today.month - 10) % 12,
        "current_fy_to_date_bn": (yearly.get(str(current)) or {}).get("obligations_bn"),
        "previous_fy_same_months_bn": None,
        "confidence": "A",
        "notes": "NIH grant obligations (award types 02-05) from USAspending.gov, by federal fiscal year (Oct-Sep).",
        "source": SOURCE,
    }
    return (yearly[latest]["obligations_bn"] if latest else 0.0), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    y = metadata["latest_full_year"]
    if not y:
        return ["no complete fiscal year returned"]
    v = metadata["yearly"][y]["obligations_bn"]
    low, high = PLAUSIBLE_BN
    return [] if low <= v <= high else [f"FY{y} NIH grants of ${v}B is outside ${low}-{high}B: check the query"]


def describe(m: dict) -> str:
    y = m["latest_full_year"]
    return f"{SIGNAL_NAME}: FY{y} NIH grant obligations ${m['yearly'][y]['obligations_bn']}B" if y else SIGNAL_NAME


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
