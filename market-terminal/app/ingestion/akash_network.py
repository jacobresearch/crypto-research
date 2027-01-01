"""Akash Network: GPU capacity, GPUs leased, customer spending and GPU prices.

Akash is a marketplace where providers offer computing capacity and customers lease
it, paying in USDC or AKT. Its Console API (console-api.akash.network) is public and
needs no account. This import keeps, per day since the network's GPU market began:

- capacity_gpus: GPUs offered by providers (provider-graph-data/gpu);
- leased_gpus: GPUs in active leases (graph-data/activeGPU);
- spend_usd: what customers paid that day, in US dollars (graph-data/dailyUUsdSpent,
  micro-dollars divided by a million);

and today's price per GPU-hour and availability by model (gpu-prices), added to a
price history that grows one day per run.

Definitions matter: capacity is what providers list, not what is reachable at any
moment, and spending is customer payments, not token rewards to providers. Utilisation
(leased / capacity) is worked out on the website from these two, with that formula.

    python -m app.ingestion.akash_network                     # update the signal
    python -m app.ingestion.akash_network --preview out.json  # no database
"""
from datetime import date
from typing import Optional

from app.ingestion.agentic import get_json, run, shrank

API = "https://console-api.akash.network/v1"
SIGNAL_NAME = "akash_gpu_network"
SOURCE_URL = "https://console.akash.network"
MICRO = 1_000_000
MIN_DAYS = 500
MAX_SHRINKAGE = 0.05


def series(data: dict) -> dict:
    """date (YYYY-MM-DD) -> value, from a graph-data answer's snapshots."""
    return {s["date"][:10]: s["value"] for s in (data or {}).get("snapshots") or [] if s.get("value") is not None}


def combine(capacity: dict, leased: dict, spend: dict) -> list:
    """One row per day any of the three has a value, oldest first."""
    days = sorted(set(capacity) | set(leased) | set(spend))
    return [{"date": d, "capacity_gpus": capacity.get(d), "leased_gpus": leased.get(d),
             "spend_usd": round(spend[d] / MICRO, 2) if d in spend else None} for d in days]


def prices(data: dict) -> list:
    """Today's GPU models with a listed price: model, memory, interface, availability, US$ per hour."""
    out = []
    for m in (data or {}).get("models") or []:
        price = m.get("price")
        if not price:
            continue
        out.append({"model": m.get("model"), "ram": m.get("ram"), "interface": m.get("interface"),
                    "total": (m.get("availability") or {}).get("total"), "available": (m.get("availability") or {}).get("available"),
                    "providers": (m.get("providerAvailability") or {}).get("total"),
                    "usd_per_hour": {k: price.get(k) for k in ("min", "max", "med", "avg", "weightedAverage")}})
    return sorted(out, key=lambda m: -(m["total"] or 0))


def build(today: date, stored: Optional[dict], conn) -> tuple:
    daily = combine(series(get_json(f"{API}/provider-graph-data/gpu")),
                    series(get_json(f"{API}/graph-data/activeGPU")),
                    series(get_json(f"{API}/graph-data/dailyUUsdSpent")))
    models = prices(get_json(f"{API}/gpu-prices"))
    history = dict((stored or {}).get("price_history") or {})
    history[today.isoformat()] = {f"{m['model']}-{m['ram']}-{m['interface']}": m["usd_per_hour"]["weightedAverage"] for m in models}
    latest = next((r for r in reversed(daily) if r["leased_gpus"] is not None and r["capacity_gpus"] is not None), {})
    metadata = {"as_of": today.isoformat(), "source": SOURCE_URL, "daily": daily, "models": models,
                "price_history": dict(sorted(history.items())), "latest": latest}
    return latest.get("leased_gpus"), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    days = len(metadata["daily"])
    if days < MIN_DAYS:
        problems.append(f"only {days} days of history")
    if stored and shrank(days, len(stored.get("daily") or []), MAX_SHRINKAGE):
        problems.append(f"history shrank from {len(stored['daily'])} to {days} days")
    if not metadata["models"]:
        problems.append("no GPU prices")
    return problems


def describe(metadata: dict) -> str:
    l = metadata["latest"]
    return f"{SIGNAL_NAME}: {l.get('leased_gpus')} of {l.get('capacity_gpus')} GPUs leased on {l.get('date')}"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
