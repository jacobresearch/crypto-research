"""Decentralised networks for robots and machines: does usage pay for the token rewards?

For each network, four daily series in US$ from DefiLlama, summed by month and over
the past 365 days:
- fees: what customers paid to use the network (GEODNET: RTK positioning access, inferred
  from its GEOD burns; Auki: AUKI spent on network credits);
- revenue and holders revenue: the part kept, and the part burnt or bought back;
- incentives: tokens paid out as rewards to the people running the hardware, valued at
  the day's price.

fees / incentives is the test: above 1, customers pay more than the network issues in
rewards; below 1, rewards are mostly funded by new tokens. Market value comes from
CoinGecko, so the website can show market value over a year's fees.

Data: DefiLlama (api.llama.fi/summary/fees and /summary/incentives) and CoinGecko, free.

    python -m app.ingestion.depin_robotics                     # update the signal
    python -m app.ingestion.depin_robotics --preview out.json  # no database
"""
from datetime import date
from typing import Optional

import requests

from app.ingestion.agentic import get_json, run
from app.ingestion.protocol_revenue import SERIES, by_month, daily, last_year
from app.ingestion.tokenization import get as coingecko

SIGNAL_NAME = "depin_robotics"
FEES_URL = "https://api.llama.fi/summary/fees/{slug}"
INCENTIVES_URL = "https://api.llama.fi/summary/incentives/{slug}"
# DefiLlama slug -> (name shown, CoinGecko id, what the network sells)
NETWORKS = {
    "geodnet": ("GEODNET", "geodnet", "centimetre-accurate positioning (RTK) for drones, robots and machinery"),
    "auki": ("Auki", "auki-labs", "shared spatial maps and machine perception for robots and devices"),
}


def series(url: str, params: dict) -> dict:
    try:
        return daily(get_json(url, params={**params, "excludeTotalDataChartBreakdown": "true"}, attempts=2))
    except requests.RequestException:
        return {}


def network(slug: str, today: date) -> Optional[dict]:
    name, gecko, sells = NETWORKS[slug]
    found = {k: series(FEES_URL.format(slug=slug), {"dataType": v}) for k, v in SERIES.items()}
    found["incentives"] = series(INCENTIVES_URL.format(slug=slug), {})
    if not found["fees"]:
        return None
    return {"slug": slug, "name": name, "coingecko_id": gecko, "sells": sells,
            "monthly": {k: by_month(v, today) for k, v in found.items()},
            "last_365d": {k: last_year(v, today) for k, v in found.items()},
            "first_day": min(found["fees"]), "source": f"https://defillama.com/protocol/{slug}"}


def build(today: date, stored: Optional[dict], conn) -> tuple:
    rows = [n for n in (network(s, today) for s in NETWORKS) if n]
    ids = ",".join(n["coingecko_id"] for n in rows)
    prices = coingecko("/simple/price", {"ids": ids, "vs_currencies": "usd", "include_market_cap": "true"}) if ids else {}
    for n in rows:
        cap = (prices.get(n["coingecko_id"]) or {}).get("usd_market_cap")
        n["market_cap_usd"] = round(cap, 2) if cap else None
    metadata = {"as_of": today.isoformat(), "networks": rows, "missing": sorted(set(NETWORKS) - {n["slug"] for n in rows})}
    total = sum(n["last_365d"]["fees"] for n in rows)
    return round(total / 1e6, 3), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    return [] if metadata["networks"] else ["no network data from DefiLlama"]


def describe(m: dict) -> str:
    parts = [f"{n['name']} fees ${n['last_365d']['fees'] / 1e6:.2f}M vs incentives ${n['last_365d']['incentives'] / 1e6:.2f}M" for n in m["networks"]]
    return f"{SIGNAL_NAME}: " + "; ".join(parts)


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
