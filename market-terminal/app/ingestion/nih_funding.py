"""NIH research grants: how much the largest funder of early biology research pays out.

From USAspending.gov (the US Treasury's public record of federal spending): grant
obligations by the National Institutes of Health, by federal fiscal year (October to
September) and by month. Obligations are money committed to grants, the best public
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
API = "https://api.usaspending.gov/api/v2/search/spending_over_time/"
SOURCE = "https://www.usaspending.gov/agency/department-of-health-and-human-services"
FIRST_FY = 2012
GRANTS = ["02", "03", "04", "05"]  # block, formula, project and cooperative-agreement grants
# NIH grants have run at roughly US$25-45B a year; far outside that is a broken query, not news.
PLAUSIBLE_BN = (10, 90)


def fiscal_year(d: date) -> int:
    return d.year + 1 if d.month >= 10 else d.year


# Filter wordings USAspending has accepted for NIH; the first that returns money is used.
AGENCY_FILTERS = [
    {"type": "awarding", "tier": "subtier", "name": "National Institutes of Health",
     "toptier_name": "Department of Health and Human Services"},
    {"type": "awarding", "tier": "subtier", "name": "National Institutes of Health"},
    {"type": "funding", "tier": "subtier", "name": "National Institutes of Health",
     "toptier_name": "Department of Health and Human Services"},
]
_last_raw: list = []


def amount(r: dict) -> float:
    """aggregated_amount, or the grant obligations field newer responses also carry."""
    return float(r.get("aggregated_amount") or r.get("Grant_Obligations") or 0)


def query(group: str, start: date, end: date, post=requests.post, agency: Optional[dict] = None) -> list:
    body = {"group": group, "filters": {
        "time_period": [{"start_date": start.isoformat(), "end_date": end.isoformat()}],
        "agencies": [agency or AGENCY_FILTERS[0]],
        "award_type_codes": GRANTS}}
    r = post(API, json=body, timeout=90)
    r.raise_for_status()
    rows = r.json().get("results") or []
    _last_raw[:] = rows[-1:]
    return rows


def pick_agency(start: date, end: date, post) -> tuple:
    for agency in AGENCY_FILTERS:
        rows = query("fiscal_year", start, end, post, agency)
        if any(amount(r) for r in rows):
            return agency, rows
    return AGENCY_FILTERS[0], rows


def build(today: date, stored: Optional[dict], conn, post=requests.post) -> tuple:
    current = fiscal_year(today)
    agency, years = pick_agency(date(FIRST_FY - 1, 10, 1), today, post)
    yearly = {}
    for r in years:
        fy = int(r["time_period"]["fiscal_year"])
        yearly[str(fy)] = {"obligations_bn": round(amount(r) / 1e9, 3), "complete": fy < current}
    months = query("month", date(current - 2, 10, 1), today, post, agency)
    monthly = {}
    for r in months:
        tp = r["time_period"]
        fy, m = int(tp["fiscal_year"]), int(tp["month"])  # USAspending counts months within the fiscal year
        cal_month = (m + 8) % 12 + 1
        cal_year = fy - 1 if cal_month >= 10 else fy
        key = f"{cal_year}-{cal_month:02d}"
        if key < today.strftime("%Y-%m"):
            monthly[key] = round(amount(r) / 1e9, 3)
    full = [y for y, v in sorted(yearly.items()) if v["complete"]]
    latest = full[-1] if full else None
    # Same months of the current and previous fiscal year, so the part year is compared fairly.
    months_in = [k for k in monthly if fiscal_year(date(int(k[:4]), int(k[5:]), 1)) == current]
    same_last = [f"{int(k[:4]) - 1}{k[4:]}" for k in months_in]
    ytd = round(sum(monthly[k] for k in months_in), 3)
    ytd_prev = round(sum(monthly.get(k, 0) for k in same_last), 3) if all(k in monthly for k in same_last) else None
    # Check the month mapping: last fiscal year's months should add up to its yearly total.
    prev = str(current - 1)
    prev_months = [v for k, v in monthly.items() if fiscal_year(date(int(k[:4]), int(k[5:]), 1)) == current - 1]
    month_check = (round(sum(prev_months) / yearly[prev]["obligations_bn"], 3)
                   if prev in yearly and yearly[prev]["obligations_bn"] and len(prev_months) == 12 else None)
    metadata = {
        "as_of": today.isoformat(),
        "month_check": month_check,
        "agency_filter": agency,
        "sample_row": _last_raw[0] if _last_raw else None,
        "yearly": yearly,
        "monthly": dict(sorted(monthly.items())),
        "latest_full_year": latest,
        "current_fy": str(current),
        "current_fy_months": len(months_in),
        "current_fy_to_date_bn": ytd if months_in else None,
        "previous_fy_same_months_bn": ytd_prev,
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
    problems = [] if low <= v <= high else [f"FY{y} NIH grants of ${v}B is outside ${low}-{high}B: check the query (last row returned: {metadata.get('sample_row')})"]
    check = metadata.get("month_check")
    if check is not None and abs(check - 1) > 0.03:
        problems.append(f"monthly figures add up to {check:.0%} of the yearly total: month numbering is off")
    return problems


def describe(m: dict) -> str:
    y = m["latest_full_year"]
    return f"{SIGNAL_NAME}: FY{y} NIH grant obligations ${m['yearly'][y]['obligations_bn']}B" if y else SIGNAL_NAME


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
