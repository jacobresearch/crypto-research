"""Hyperliquid perpetual futures volume, split by who listed the market.

Since HIP-3, outside teams can deploy their own perpetual markets on Hyperliquid
(each deployer runs a separate "perp dex", such as trade[XYZ]'s "xyz"). Hyperliquid's
public info API lists the deployers (perpDexs) and gives each market's notional volume
over the past 24 hours (metaAndAssetCtxs, dayNtlVlm). The API has no history, so this
import keeps one row per run in `daily`, and history builds from the first run.

Each row is the 24 hours to the time of the run (about 04:00 UTC), so it is close to,
but not exactly, a calendar day.

Data: api.hyperliquid.xyz/info (free, no key).

    python -m app.ingestion.hyperliquid_markets                     # update the signal
    python -m app.ingestion.hyperliquid_markets --preview out.json  # no database
"""
import time
from datetime import date, datetime, timezone
from typing import Optional

import requests

from app.ingestion.agentic import run

SIGNAL_NAME = "hyperliquid_markets"
API = "https://api.hyperliquid.xyz/info"
SOURCE_URL = "https://app.hyperliquid.xyz/trade"
NATIVE = "Hyperliquid"
ATTEMPTS = 3
MIN_NATIVE_VOLUME_USD = 1e8


def post(body: dict):
    for attempt in range(1, ATTEMPTS + 1):
        try:
            r = requests.post(API, json=body, timeout=60)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError):
            if attempt == ATTEMPTS:
                raise
            time.sleep(10 * attempt)


def dex_volume(dex: Optional[str]) -> tuple:
    """(24h notional volume in US$, open interest in US$, market count) for one perp dex ('' is Hyperliquid's own)."""
    body = {"type": "metaAndAssetCtxs"}
    if dex:
        body["dex"] = dex
    meta, ctxs = post(body)
    volume = sum(float(c.get("dayNtlVlm") or 0) for c in ctxs)
    oi = sum(float(c.get("openInterest") or 0) * float(c.get("markPx") or 0) for c in ctxs)
    return round(volume, 2), round(oi, 2), len(meta.get("universe") or [])


def deployers(data: list) -> list:
    """The outside deployers: name, full name. The first entry (null) is Hyperliquid itself."""
    return [{"name": d["name"], "full_name": d.get("fullName") or d.get("full_name") or d["name"]} for d in data or [] if d]


def build(today: date, stored: Optional[dict], conn) -> tuple:
    rows = []
    v, oi, n = dex_volume(None)
    rows.append({"dex": "", "name": NATIVE, "volume_24h_usd": v, "open_interest_usd": oi, "markets": n})
    for d in deployers(post({"type": "perpDexs"})):
        try:
            v, oi, n = dex_volume(d["name"])
        except (requests.RequestException, ValueError, TypeError):
            continue  # one deployer's answer failing shouldn't stop the rest
        rows.append({"dex": d["name"], "name": d["full_name"], "volume_24h_usd": v, "open_interest_usd": oi, "markets": n})
    daily = [r for r in (stored or {}).get("daily") or [] if r["date"] != today.isoformat()]
    daily.append({"date": today.isoformat(), "taken_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
                  "volume_usd": {r["dex"] or NATIVE: r["volume_24h_usd"] for r in rows}})
    names = dict((stored or {}).get("names") or {})
    names.update({r["dex"] or NATIVE: r["name"] for r in rows})
    total = sum(r["volume_24h_usd"] for r in rows)
    metadata = {"as_of": today.isoformat(), "source": SOURCE_URL, "latest": rows, "names": names,
                "daily": sorted(daily, key=lambda r: r["date"]), "total_24h_usd": round(total, 2)}
    return round(total / 1e9, 3), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    native = next(r for r in metadata["latest"] if r["name"] == NATIVE)
    return [] if native["volume_24h_usd"] >= MIN_NATIVE_VOLUME_USD else [f"Hyperliquid's own volume only ${native['volume_24h_usd']:,.0f}"]


def describe(m: dict) -> str:
    return f"{SIGNAL_NAME}: ${m['total_24h_usd'] / 1e9:.1f}B in 24h across {len(m['latest'])} deployers; {len(m['daily'])} days kept"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
