"""DePIN tokens: what they are worth, how much supply is still to come, and how they did.

For each network, from CoinGecko's public API: market value, fully diluted value (every
token that will ever exist, at today's price), circulating and total supply, 24-hour
volume and price change over 30 days and a year. The gap between fully diluted and
market value is supply still to be released, mostly as rewards to hardware operators:
the selling pressure usage has to absorb.

CoinGecko ids are found by searching each network's name and keeping the result with
the expected symbol and the best market-cap rank; the id used is recorded, so a wrong
match is visible.

Usage and revenue are not here: of these networks only GEODNET and Auki publish fees
that DefiLlama tracks (app.ingestion.depin_robotics); the rest report usage on their own
sites or Dune dashboards, not through a free API.

    python -m app.ingestion.depin_markets                     # update the signal
    python -m app.ingestion.depin_markets --preview out.json  # no database
"""
import time
from datetime import date
from typing import Optional

from app.ingestion.agentic import run
from app.ingestion.tokenization import PAUSE_SECONDS, get

SIGNAL_NAME = "depin_markets"
SOURCE_URL = "https://www.coingecko.com/en/categories/depin"
# (search term, symbol, name shown, what the network sells or collects, sector)
NETWORKS = [
    ("helium", "HNT", "Helium", "wireless coverage and mobile data offload", "Wireless"),
    ("grass", "GRASS", "Grass", "spare internet bandwidth, sold as web data for AI", "AI data"),
    ("silencio", "SLC", "Silencio", "noise measurements from phones", "Sensor data"),
    ("kled", "KLED", "Kled AI", "photos, video and other personal data licensed to AI labs", "AI data"),
    ("natix", "NATIX", "NATIX", "street-level camera data from drivers, for maps and autonomy", "Mapping"),
    ("geodnet", "GEOD", "GEODNET", "centimetre-accurate positioning for machines", "Positioning"),
    ("auki", "AUKI", "Auki", "shared spatial maps for robots and devices", "Spatial computing"),
    ("io.net", "IO", "io.net", "GPU computing", "Compute"),
    ("akash", "AKT", "Akash", "GPU and cloud computing", "Compute"),
]
MIN_FOUND = 6


def resolve(term: str, symbol: str, known: dict) -> Optional[str]:
    if known.get(symbol):
        return known[symbol]
    coins = (get("/search", {"query": term}) or {}).get("coins") or []
    time.sleep(PAUSE_SECONDS)
    matches = [c for c in coins if (c.get("symbol") or "").upper() == symbol]
    matches.sort(key=lambda c: c.get("market_cap_rank") or 10 ** 9)
    return matches[0]["id"] if matches else None


def row(coin: dict, meta: tuple) -> dict:
    _, symbol, name, sells, sector = meta
    cap, fdv = coin.get("market_cap") or 0, coin.get("fully_diluted_valuation")
    return {"id": coin["id"], "symbol": symbol, "name": name, "sells": sells, "sector": sector,
            "price_usd": coin.get("current_price"), "market_cap_usd": cap or None, "fdv_usd": fdv,
            "circulating_supply": coin.get("circulating_supply"), "total_supply": coin.get("total_supply"),
            "max_supply": coin.get("max_supply"), "volume_24h_usd": coin.get("total_volume"),
            "change_30d_pct": coin.get("price_change_percentage_30d_in_currency"),
            "change_1y_pct": coin.get("price_change_percentage_1y_in_currency"),
            "circulating_share": round(coin["circulating_supply"] / coin["total_supply"], 4)
            if coin.get("circulating_supply") and coin.get("total_supply") else None}


def build(today: date, stored: Optional[dict], conn) -> tuple:
    known = {r["symbol"]: r["id"] for r in (stored or {}).get("networks") or []}
    ids = {}
    for meta in NETWORKS:
        found = resolve(meta[0], meta[1], known)
        if found:
            ids[found] = meta
    coins = get("/coins/markets", {"vs_currency": "usd", "ids": ",".join(ids), "price_change_percentage": "30d,1y"}) if ids else []
    rows = [row(c, ids[c["id"]]) for c in coins or [] if c["id"] in ids]
    rows.sort(key=lambda r: -(r["market_cap_usd"] or 0))
    missing = [m[2] for m in NETWORKS if m[1] not in {r["symbol"] for r in rows}]
    metadata = {"as_of": today.isoformat(), "source": SOURCE_URL, "networks": rows, "missing": missing}
    return round(sum(r["market_cap_usd"] or 0 for r in rows) / 1e9, 3), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    n = len(metadata["networks"])
    return [] if n >= MIN_FOUND else [f"only {n} networks found; missing {metadata['missing']}"]


def describe(m: dict) -> str:
    return f"{SIGNAL_NAME}: {len(m['networks'])} networks; missing {m['missing'] or 'none'}"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
