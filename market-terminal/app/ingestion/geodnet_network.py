"""GEODNET's own live network figures, kept as a daily record.

geodnet.com shows four live numbers: base stations, countries, RTK usage in GB (running
total) and "ARR data revenue" (annual recurring revenue from selling correction data).
There is no public API for them, so we read the home page once a day and keep each day's
reading. Nothing is filled in: a day the page can't be read stays missing.

Derived each day: data revenue per station (ARR / stations) and, between two readings,
GB used per day (the change in the running total divided by the days between).

Confidence: class B (figures the company publishes about itself, not independently checked).
DefiLlama's fee series for GEODNET (depin_robotics) is the independent cross-check.

    python -m app.ingestion.geodnet_network                     # update the signal
    python -m app.ingestion.geodnet_network --preview out.json  # no database
"""
import re
from datetime import date
from html import unescape
from typing import Optional

import requests

from app.ingestion.agentic import run

SIGNAL_NAME = "geodnet_network"
SOURCE = "https://geodnet.com/"
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                         "(KHTML, like Gecko) Chrome/126.0 Safari/537.36",
           "Accept": "text/html,application/xhtml+xml", "Accept-Language": "en-GB,en;q=0.9"}
PATTERNS = {
    "stations": r"([\d,]{4,})\s*Base stations",
    "countries": r"(\d{2,3})\s*Countries",
    "usage_gb": r"([\d,]{4,})\s*Usage \(GB\)",
    "arr_usd_m": r"\$\s*([\d.]+)\s*M\s*ARR data revenue",
}
# Readings outside these are treated as a page change, not data.
BOUNDS = {"stations": (1_000, 1_000_000), "countries": (10, 250),
          "usage_gb": (1_000, 1_000_000_000), "arr_usd_m": (0.1, 10_000)}


def page_text(html: str) -> str:
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html)))


def read_figures(html: str) -> dict:
    text, found = page_text(html), {}
    for key, pattern in PATTERNS.items():
        m = re.search(pattern, text, flags=re.I)
        if not m:
            continue
        value = float(m.group(1).replace(",", ""))
        low, high = BOUNDS[key]
        if low <= value <= high:
            found[key] = value if key == "arr_usd_m" else int(value)
    return found


def derive(history: dict) -> dict:
    """Per-day derived figures from the stored readings; only between real readings."""
    days = sorted(history)
    out = {}
    for i, d in enumerate(days):
        r = history[d]
        row = {}
        if r.get("arr_usd_m") and r.get("stations"):
            row["arr_per_station_usd"] = round(r["arr_usd_m"] * 1e6 / r["stations"], 2)
        if i and r.get("usage_gb") and history[days[i - 1]].get("usage_gb"):
            gap = (date.fromisoformat(d) - date.fromisoformat(days[i - 1])).days
            change = r["usage_gb"] - history[days[i - 1]]["usage_gb"]
            if gap and change >= 0:
                row["gb_per_day"] = round(change / gap, 1)
        if row:
            out[d] = row
    return out


def build(today: date, stored: Optional[dict], conn, fetch=None) -> tuple:
    history = dict((stored or {}).get("history") or {})
    html = fetch() if fetch else requests.get(SOURCE, headers=HEADERS, timeout=30).text
    figures = read_figures(html)
    if figures:
        history[today.isoformat()] = figures
    latest_day = max(history) if history else None
    metadata = {
        "as_of": today.isoformat(),
        "read_today": bool(figures),
        "missing_today": sorted(set(PATTERNS) - set(figures)),
        "history": dict(sorted(history.items())),
        "derived": derive(history),
        "latest": {"date": latest_day, **(history[latest_day] if latest_day else {})},
        "confidence": "B",
        "notes": {
            "stations": "base stations GEODNET shows as live on its home page",
            "usage_gb": "running total of RTK correction data used, in GB",
            "arr_usd_m": "GEODNET's stated annual recurring revenue from correction data, US$ millions",
        },
        "source": SOURCE,
    }
    return float(figures.get("stations") or 0), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    if not metadata["read_today"]:
        return ["could not read GEODNET's live figures from the home page (layout changed?)"]
    problems = []
    if metadata["missing_today"]:
        problems.append("missing today: " + ", ".join(metadata["missing_today"]))
    prev = (stored or {}).get("latest") or {}
    now = metadata["latest"]
    if prev.get("stations") and now.get("stations") and abs(now["stations"] / prev["stations"] - 1) > 0.25:
        problems.append(f"stations moved from {prev['stations']:,} to {now['stations']:,} in one reading")
    return problems


def describe(m: dict) -> str:
    x = m["latest"]
    parts = [f"{x['stations']:,} stations" if x.get("stations") else None,
             f"{x['countries']} countries" if x.get("countries") else None,
             f"ARR ${x['arr_usd_m']}M" if x.get("arr_usd_m") else None]
    return f"{SIGNAL_NAME} ({x.get('date')}): " + ", ".join(p for p in parts if p)


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
