"""io.net: GPUs registered, verified and active, recorded daily.

io.net's explorer reads a public endpoint (api.io.solutions/v1/io-explorer/network/info)
with three GPU counts: total (every device ever registered), verified (passed io.net's
checks) and active (the explorer's "active" count, taken as GPUs currently online and
working; io.net does not define it on that endpoint). The endpoint has no history, so
this import keeps its own, one row a day from the first run.

The gap between registered and active GPUs is the point: registration is not supply
anyone can use, and neither is demand.

    python -m app.ingestion.ionet_network                     # record today's counts
    python -m app.ingestion.ionet_network --preview out.json  # no database
"""
from datetime import date
from typing import Optional

from app.ingestion.agentic import get_json, run

SIGNAL_NAME = "ionet_network"
URL = "https://api.io.solutions/v1/io-explorer/network/info"
SOURCE_URL = "https://explorer.io.net"
FIELDS = ("active_gpu", "verified_gpu", "total_gpu", "active_cpu", "verified_cpu", "total_cpu")


def snapshot(answer: dict) -> dict:
    rows = (answer or {}).get("data") or []
    row = next((r for r in rows if r.get("name") == "io.net"), rows[0] if rows else {})
    return {k: row.get(k) for k in FIELDS}


def build(today: date, stored: Optional[dict], conn) -> tuple:
    daily = dict((stored or {}).get("daily") or {})
    daily[today.isoformat()] = snapshot(get_json(URL))
    daily = dict(sorted(daily.items()))
    latest = daily[today.isoformat()]
    return latest.get("active_gpu"), {"as_of": today.isoformat(), "source": SOURCE_URL, "daily": daily, "latest": latest}


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    l = metadata["latest"]
    if not l.get("total_gpu") or l.get("active_gpu") is None:
        return ["io.net counts missing"]
    return []


def describe(metadata: dict) -> str:
    l = metadata["latest"]
    return f"{SIGNAL_NAME}: {l['active_gpu']} active of {l['verified_gpu']} verified and {l['total_gpu']} registered GPUs"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
