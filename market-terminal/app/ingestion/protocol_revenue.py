"""Where the fees of large crypto protocols go: to token holders, to the protocol, or to
the people who supply the capital.

For each protocol, DefiLlama publishes three daily series:
- fees: everything users paid to use the protocol;
- revenue: the part the protocol keeps (its treasury plus token holders);
- holders revenue: the part passed to token holders, through buybacks, burns or
  payments to stakers (for Hyperliquid, the Assistance Fund's buybacks of HYPE).

fees - revenue is what went to liquidity providers, lenders or other suppliers, and
revenue - holders revenue is what the protocol kept. This import sums each series by
month for 25 months and over the past 365 days.

Data: DefiLlama's free fees API (api.llama.fi/summary/fees), no key.

    python -m app.ingestion.protocol_revenue                     # update the signal
    python -m app.ingestion.protocol_revenue --preview out.json  # no database
"""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Optional

import requests

from app.ingestion.agentic import get_json, run

SIGNAL_NAME = "protocol_revenue"
API = "https://api.llama.fi/summary/fees/{slug}"
SOURCE_URL = "https://defillama.com/fees"
SERIES = {"fees": "dailyFees", "revenue": "dailyRevenue", "holders": "dailyHoldersRevenue"}
# DefiLlama slug -> name shown. Chosen for size and for having a token-holder share.
PROTOCOLS = {
    "hyperliquid": "Hyperliquid", "pump": "Pump.fun", "jupiter": "Jupiter", "aave": "Aave",
    "ethena": "Ethena", "sky": "Sky", "pendle": "Pendle", "raydium": "Raydium",
    "uniswap": "Uniswap", "aerodrome": "Aerodrome", "morpho": "Morpho", "lido": "Lido",
}
MONTHS = 25
MIN_PROTOCOLS = 8


def daily(data: dict) -> dict:
    return {datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d"): float(v or 0)
            for ts, v in (data or {}).get("totalDataChart") or []}


def by_month(days: dict, today: date) -> dict:
    out = defaultdict(float)
    for d, v in days.items():
        out[d[:7]] += v
    keep = sorted(m for m in out if m <= today.strftime("%Y-%m"))[-MONTHS:]
    return {m: round(out[m], 2) for m in keep}


def last_year(days: dict, today: date) -> float:
    start = (today - timedelta(days=365)).isoformat()
    return round(sum(v for d, v in days.items() if start <= d < today.isoformat()), 2)


def protocol(slug: str, today: date) -> Optional[dict]:
    series = {}
    for key, data_type in SERIES.items():
        try:
            series[key] = daily(get_json(API.format(slug=slug), params={"dataType": data_type, "excludeTotalDataChartBreakdown": "true"}, attempts=2))
        except requests.RequestException:
            series[key] = {}  # DefiLlama has no such series for this protocol
    if not series["fees"]:
        return None
    return {"slug": slug, "name": PROTOCOLS[slug],
            "monthly": {k: by_month(v, today) for k, v in series.items()},
            "last_365d": {k: last_year(v, today) for k, v in series.items()},
            "has_holders": bool(series["holders"])}


def build(today: date, stored: Optional[dict], conn) -> tuple:
    found = [p for p in (protocol(s, today) for s in PROTOCOLS) if p]
    found.sort(key=lambda p: -p["last_365d"]["fees"])
    metadata = {"as_of": today.isoformat(), "source": SOURCE_URL, "protocols": found,
                "missing": sorted(set(PROTOCOLS) - {p["slug"] for p in found})}
    return round(sum(p["last_365d"]["holders"] for p in found) / 1e6, 1), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if len(metadata["protocols"]) < MIN_PROTOCOLS:
        problems.append(f"only {len(metadata['protocols'])} protocols found; missing {metadata['missing']}")
    return problems


def describe(m: dict) -> str:
    return f"{SIGNAL_NAME}: {len(m['protocols'])} protocols; missing {m['missing'] or 'none'}"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
