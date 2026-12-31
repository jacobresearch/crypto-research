"""Stablecoins in circulation, by the currency they track, from 2017.

The US dollar value of every stablecoin DefiLlama tracks, grouped by peg. The
dollar's share shows how far the digital economy runs on dollars: holding a
dollar stablecoin is holding a claim on dollar assets, mostly US Treasury bills.

Stored as month ends, plus the latest day, to keep the row small.

Data: DefiLlama stablecoins API (https://stablecoins.llama.fi). Free, no key.

    python -m app.ingestion.stablecoin_supply                      # upsert into signals
    python -m app.ingestion.stablecoin_supply --preview out.json   # write a file, no database
"""
from datetime import date, datetime, timezone
from typing import Optional

from app.ingestion.agentic import get_json, run, shrank

CHART_URL = "https://stablecoins.llama.fi/stablecoincharts/all"
SOURCE_URL = "https://defillama.com/stablecoins"
SIGNAL_NAME = "stablecoin_supply"

# DefiLlama's peg types to names. "peggedVAR" is coins pegged to a basket or to
# inflation rather than one currency; it goes into Other with the rest.
PEGS = {
    "peggedUSD": "US dollar",
    "peggedEUR": "Euro",
}
OTHER = "Other"
# Non-dollar pegs named in the latest breakdown.
TOP_OTHER_PEGS = 8

# Limits outside which the download must be wrong.
MIN_TOTAL_USD = 50e9
MAX_AGE_DAYS = 3
# Supply can fall fast in a run, but not by this much between two daily imports.
MAX_SHRINKAGE = 0.25


def day_of(point: dict) -> str:
    return datetime.fromtimestamp(int(point["date"]), tz=timezone.utc).date().isoformat()


def grouped(point: dict) -> dict:
    """US$ value by currency group, in billions."""
    groups = {}
    for peg, usd in (point.get("totalCirculatingUSD") or {}).items():
        name = PEGS.get(peg, OTHER)
        groups[name] = groups.get(name, 0) + (usd or 0)
    return {k: round(v / 1e9, 3) for k, v in groups.items()}


def build_metadata(points: list, today: date) -> dict:
    by_day = {day_of(p): p for p in points}
    days = sorted(by_day)
    # The last day of each month, then the latest day if the month is not over.
    month_ends = {}
    for d in days:
        month_ends[d[:7]] = d
    months = {m: grouped(by_day[d]) for m, d in sorted(month_ends.items())}
    latest = by_day[days[-1]]
    latest_usd = latest.get("totalCirculatingUSD") or {}
    others = sorted(
        ((peg.removeprefix("pegged"), usd) for peg, usd in latest_usd.items() if peg != "peggedUSD" and usd),
        key=lambda kv: -kv[1],
    )
    total = lambda g: sum(g.values())
    year_ago = next((d for d in reversed(days) if d <= f"{int(days[-1][:4]) - 1}{days[-1][4:]}"), None)
    return {
        "as_of": today.isoformat(),
        "latest_day": days[-1],
        "months": months,
        "latest": grouped(latest),
        "latest_total": round(total(grouped(latest)), 3),
        "year_ago_day": year_ago,
        "year_ago": grouped(by_day[year_ago]) if year_ago else None,
        "top_other_pegs": [[peg, round(usd / 1e9, 3)] for peg, usd in others[:TOP_OTHER_PEGS]],
        "source": SOURCE_URL,
    }


def find_problems(metadata: dict, stored: Optional[dict], today: Optional[date] = None) -> list:
    today = today or date.today()
    problems = []
    if metadata["latest_total"] * 1e9 < MIN_TOTAL_USD:
        problems.append(f"total supply is only ${metadata['latest_total']:.1f}B")
    if (today - date.fromisoformat(metadata["latest_day"])).days > MAX_AGE_DAYS:
        problems.append(f"latest day is {metadata['latest_day']}")
    if "US dollar" not in metadata["latest"]:
        problems.append("no US dollar stablecoins in the latest day")
    if stored and shrank(metadata["latest_total"], stored.get("latest_total"), MAX_SHRINKAGE):
        problems.append(f"total fell from ${stored['latest_total']:.1f}B to ${metadata['latest_total']:.1f}B")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    points = get_json(CHART_URL)
    if not isinstance(points, list) or not points:
        raise ValueError(f"Unexpected DefiLlama response: {str(points)[:300]}")
    metadata = build_metadata(points, today)
    return metadata["latest"].get("US dollar"), metadata


def describe(m: dict) -> str:
    usd = m["latest"].get("US dollar", 0)
    return f"${usd:.1f}B in dollar stablecoins, {usd / m['latest_total'] * 100:.1f}% of ${m['latest_total']:.1f}B on {m['latest_day']}"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
