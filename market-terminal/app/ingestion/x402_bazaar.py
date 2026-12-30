"""Daily snapshot of the paid API resources listed in Coinbase's x402 Bazaar.

x402 lets a web service charge per request: the client pays, usually in USDC,
and a facilitator settles the payment on-chain. The Bazaar is Coinbase's public
directory of x402 resources. For each it lists the asking price and network,
and the paid calls and distinct payers over the last 30 days.

The 30-day calls describe Bazaar-listed resources only, and are not all made by
autonomous agents, so they measure x402 activity in the directory rather than
agentic commerce as a whole. They are reported as calls, not dollars: some
listings state prices in units that make calls times price meaningless.

Data: Coinbase Developer Platform, x402 discovery API (public).

    python -m app.ingestion.x402_bazaar                      # upsert into signals
    python -m app.ingestion.x402_bazaar --preview out.json   # write a file, no database
"""
import statistics
from collections import defaultdict
from datetime import date
from typing import Optional
from urllib.parse import urlparse

from app.ingestion.agentic import get_json, run, shrank

API_URL = "https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources"
SOURCE_URL = "https://docs.cdp.coinbase.com/x402/bazaar"
SIGNAL_NAME = "x402_bazaar"
PAGE_SIZE = 1000
TOP_SERVICES = 10

# x402 names networks both by CAIP-2 id and by an older short name.
NETWORKS = {
    "eip155:8453": "Base", "base": "Base",
    "solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp": "Solana", "solana": "Solana",
    "eip155:42161": "Arbitrum", "eip155:137": "Polygon", "polygon": "Polygon",
    "eip155:1": "Ethereum", "eip155:10": "Optimism", "eip155:43114": "Avalanche", "avalanche": "Avalanche",
    "eip155:42220": "Celo", "eip155:196": "X Layer", "eip155:4663": "Robinhood Chain",
    "eip155:1776": "Injective", "eip155:8217": "Kaia", "xrpl:0": "XRP Ledger",
    "bip122:000000000019d6689c085ae165831e93": "Bitcoin",
}
TESTNETS = {
    "eip155:84532", "base-sepolia", "solana:EtWTRABZaYq6iMfeYKouRu166VU2xqa1", "solana-devnet",
    "eip155:11155111", "eip155:80002", "eip155:43113", "eip155:421614", "avalanche-fuji", "polygon-amoy",
}
# USDC, the 6-decimal asset prices are read in.
USDC = {
    "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913",  # Base
    "epjfwdd5aufqssqem2qn1xzybapc8g4wegggzwytdt1v",  # Solana
}

# Limits outside which the download must be wrong.
MIN_RESOURCES = 10_000
MAX_SHRINKAGE = 0.50


def fetch_items() -> list:
    items, offset = [], 0
    while True:
        page = get_json(API_URL, {"limit": PAGE_SIZE, "offset": offset})
        items += page.get("items") or []
        offset += PAGE_SIZE
        if not page.get("items") or offset >= page["pagination"]["total"]:
            return items


def build_metadata(items: list, today: date) -> dict:
    networks, prices = defaultdict(int), []
    services = defaultdict(lambda: {"resources": 0, "calls": 0, "payers": 0})
    resources = 0
    for item in items:
        accepts = (item.get("accepts") or [{}])[0]
        network = accepts.get("network") or "unknown"
        if network in TESTNETS:
            continue
        resources += 1
        networks[NETWORKS.get(network, "Other")] += 1
        if str(accepts.get("asset", "")).lower() in USDC:
            try:
                prices.append(int(accepts.get("amount") or accepts.get("maxAmountRequired")) / 1e6)
            except (TypeError, ValueError):
                pass
        quality = item.get("quality") or {}
        service = services[urlparse(item.get("resource", "")).netloc or "unknown"]
        service["resources"] += 1
        service["calls"] += int(quality.get("l30DaysTotalCalls") or 0)
        # Payers can't be added across resources without counting some twice,
        # so a service's figure is its busiest resource's: a lower bound.
        service["payers"] = max(service["payers"], int(quality.get("l30DaysUniquePayers") or 0))

    ranked = sorted(({"host": h, **s} for h, s in services.items()), key=lambda s: -s["calls"])
    calls = sum(s["calls"] for s in ranked)
    others = ranked[TOP_SERVICES:]
    return {
        "as_of": today.isoformat(),
        "resources": resources,
        "services": len(ranked),
        "calls_30d": calls,
        "networks": dict(sorted(networks.items(), key=lambda kv: -kv[1])),
        "median_price_usd": statistics.median(prices) if prices else None,
        "price_quartiles_usd": statistics.quantiles(prices, n=4) if len(prices) > 3 else None,
        "top_services": ranked[:TOP_SERVICES],
        "other_services": {
            "services": len(others),
            "resources": sum(s["resources"] for s in others),
            "calls": sum(s["calls"] for s in others),
        },
        "top_share": {str(n): round(sum(s["calls"] for s in ranked[:n]) / calls * 100, 1) if calls else None for n in (1, 10, 100)},
        "source": SOURCE_URL,
    }


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if metadata["resources"] < MIN_RESOURCES:
        problems.append(f"only {metadata['resources']} resources")
    if not metadata["calls_30d"]:
        problems.append("no calls in the last 30 days")
    if stored and shrank(metadata["resources"], stored.get("resources"), MAX_SHRINKAGE):
        problems.append(f"resources fell from {stored['resources']} to {metadata['resources']}")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    metadata = build_metadata(fetch_items(), today)
    return metadata["resources"], metadata


def describe(m: dict) -> str:
    return (f"{m['resources']:,} resources from {m['services']:,} services, {m['calls_30d']:,} calls in 30 days, "
            f"top service {m['top_share']['1']}% of calls, median price ${m['median_price_usd']}")


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
