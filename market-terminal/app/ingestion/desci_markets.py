"""DeSci tokens: decentralised-science projects' market value, supply still to come and trading.

From CoinGecko's public API, its Decentralized Science (DeSci) category: every token in it,
with market value, fully diluted value, 24-hour volume and price change. Kept alongside:
how much of the category sits in tokens trading under US$30 million, and how thin trading
is (24-hour volume as a share of market value).

The test for DeSci is money reaching research, not token prices; the projects' own reports
of funds deployed come through the disclosure collector (app.depin_disclosures --set desci).

    python -m app.ingestion.desci_markets                     # update the signal
    python -m app.ingestion.desci_markets --preview out.json  # no database
"""
from datetime import date
from typing import Optional

from app.ingestion.agentic import run
from app.ingestion.tokenization import get

SIGNAL_NAME = "desci_markets"
CATEGORY = "decentralized-science-desci"
SOURCE = "https://www.coingecko.com/en/categories/decentralized-science-desci"
SMALL_CAP_USD = 30e6
# CoinGecko's category also counts data, storage and compute networks (OriginTrail, Silencio,
# Gridcoin). These are the ones funding biology and drug research, shown on the Biotech page.
BIO_IDS = {"bio-protocol": "Launches and funds research DAOs (bioDAOs)",
           "vitadao": "Funds longevity research",
           "researchcoin": "Pays for peer review and open research (ResearchHub)",
           "hairdao": "Funds hair-loss research",
           "nova-3": "Bittensor subnet for drug discovery (NOVA)"}
MIN_CAP_USD = 1e6  # below this a token is too thin to say anything about


def median(values: list) -> Optional[float]:
    v = sorted(values)
    if not v:
        return None
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else round((v[mid - 1] + v[mid]) / 2, 4)


def row(c: dict) -> dict:
    cap, vol = c.get("market_cap") or 0, c.get("total_volume") or 0
    return {"id": c["id"], "symbol": (c.get("symbol") or "").upper(), "name": c.get("name"),
            "price_usd": c.get("current_price"), "market_cap_usd": cap or None,
            "fdv_usd": c.get("fully_diluted_valuation"), "volume_24h_usd": vol or None,
            "turnover": round(vol / cap, 4) if cap else None,
            "change_30d_pct": c.get("price_change_percentage_30d_in_currency"),
            "change_1y_pct": c.get("price_change_percentage_1y_in_currency"),
            "bio": c["id"] in BIO_IDS, "does": BIO_IDS.get(c["id"]),
            "circulating_share": round(c["circulating_supply"] / c["total_supply"], 4)
            if c.get("circulating_supply") and c.get("total_supply") else None}


def build(today: date, stored: Optional[dict], conn, fetch=get) -> tuple:
    coins = fetch("/coins/markets", {"vs_currency": "usd", "category": CATEGORY, "per_page": 100,
                                     "price_change_percentage": "30d,1y"}) or []
    tokens = [row(c) for c in coins if (c.get("market_cap") or 0) >= MIN_CAP_USD]
    tokens.sort(key=lambda r: -(r["market_cap_usd"] or 0))
    total = sum(t["market_cap_usd"] or 0 for t in tokens)
    bio = [t for t in tokens if t["bio"]]
    small = [t for t in tokens if (t["market_cap_usd"] or 0) < SMALL_CAP_USD]
    history = dict((stored or {}).get("history_market_cap_musd") or {})
    history[today.isoformat()] = round(total / 1e6, 1)
    metadata = {
        "as_of": today.isoformat(), "tokens": tokens,
        "total_market_cap_usd": round(total), "bio_market_cap_usd": round(sum(t["market_cap_usd"] or 0 for t in bio)),
        "bio_tokens": len(bio), "total_fdv_usd": round(sum(t["fdv_usd"] or 0 for t in tokens)),
        "small_cap_share_of_tokens": round(len(small) / len(tokens), 3) if tokens else None,
        "median_turnover": median([t["turnover"] for t in tokens if t["turnover"] is not None]),
        "history_market_cap_musd": dict(sorted(history.items())[-730:]),
        "source": SOURCE,
        "notes": f"CoinGecko's DeSci category, tokens worth at least US${MIN_CAP_USD / 1e6:.0f}M.",
    }
    return round(total / 1e9, 3), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    n = len(metadata["tokens"])
    return [] if n >= 5 else [f"only {n} DeSci tokens returned"]


def describe(m: dict) -> str:
    return f"{SIGNAL_NAME}: {len(m['tokens'])} tokens worth ${m['total_market_cap_usd'] / 1e6:,.0f}M"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
