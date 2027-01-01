"""Tokens served each day by crypto-native AI inference providers.

Each provider is read from its own public data where it publishes it, and from
its OpenRouter provider page where its only public figure is its OpenRouter
traffic. Tokens are input plus output, with cached input included where the
source reports it. Only complete UTC days are kept.

Sources are read independently: one failing keeps its stored days and is
listed in `failed`, so the rest still update. Days accumulate from run to run,
which matters for sources that publish only their last 30 days.

Sources:
  Surplus      https://api.surplusintelligence.ai/api/analytics/usage
  AntSeed      https://antseedstats.com/api/v1/network/daily
  Chutes       https://api.chutes.ai/invocations/stats/llm
  NEAR AI      https://near.ai/stats
  Engy (SN53)  https://engy.ai/usage
  Orbio        https://www.orbio.so/analytics
  OpenRouter   https://openrouter.ai/provider/<slug> (providers whose only public figure is OpenRouter)

    python -m app.ingestion.crypto_inference                      # upsert into signals
    python -m app.ingestion.crypto_inference --preview out.json   # write a file, no database
"""
import json
import re
import time
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Optional

import requests

from app.ingestion.agentic import ATTEMPTS, TIMEOUT_SECONDS, run, shrank

SIGNAL_NAME = "crypto_inference_tokens"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; jacobjoseph.net research data)", "accept": "*/*"}
# Days kept, and days asked of sources that take a date range.
KEEP_DAYS = 365
FETCH_DAYS = 120

SURPLUS_URL = "https://api.surplusintelligence.ai/api/analytics/usage"
ANTSEED_URL = "https://antseedstats.com/api/v1/network/daily"
CHUTES_URL = "https://api.chutes.ai/invocations/stats/llm"
NEAR_URL = "https://near.ai/stats"
ENGY_URL = "https://engy.ai/usage"
ORBIO_URL = "https://www.orbio.so/analytics"
OPENROUTER_URL = "https://openrouter.ai/provider/{slug}"

# Provider name -> (how it is measured, source page). Order is for display only.
PROVIDERS = {
    "Surplus": ("Own platform", "https://surplusintelligence.ai"),
    "Pearl Research": ("OpenRouter only", "https://openrouter.ai/provider/pearl-research"),
    "NEAR AI": ("Own platform", NEAR_URL),
    "Engy (SN53)": ("Own platform", ENGY_URL),
    "Orbio": ("Own platform", ORBIO_URL),
    "AntSeed": ("Own platform, settled on-chain", "https://antseedstats.com"),
    "Venice": ("OpenRouter only", "https://openrouter.ai/provider/venice"),
    "Chutes (SN64)": ("Own platform", "https://chutes.ai/app/research"),
    "Darkbloom": ("OpenRouter only", "https://openrouter.ai/provider/darkbloom"),
    "AkashML": ("OpenRouter only", "https://openrouter.ai/provider/akashml"),
    "io.net": ("OpenRouter only", "https://openrouter.ai/provider/io-net"),
}
OPENROUTER_SLUGS = {"Pearl Research": "pearl-research", "Venice": "venice", "Darkbloom": "darkbloom",
                    "AkashML": "akashml", "io.net": "io-net"}

# Limits outside which the data must be wrong.
MIN_PROVIDERS_READ = 6
MIN_LATEST_TOTAL = 100e9
MAX_SHRINKAGE = 0.6


def fetch(url: str, params: Optional[dict] = None) -> requests.Response:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            res = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT_SECONDS)
            res.raise_for_status()
            return res
        except requests.RequestException:
            if attempt == ATTEMPTS:
                raise
            time.sleep(10 * attempt)


def page_data(html: str) -> str:
    """A Next.js page's embedded data, with its escaped quotes undone so it reads as JSON."""
    return html.replace('\\"', '"')


def n(v) -> float:
    return float(v or 0)


# --- parsers: each takes the source's response and returns {date: tokens} ---

def parse_surplus(j: dict) -> dict:
    return {d["date"]: n(d.get("input_tokens")) + n(d.get("output_tokens")) for d in j.get("daily", [])}


def parse_antseed(j: dict) -> dict:
    return {d["day"]: n(d.get("tokens_in")) + n(d.get("tokens_out")) for d in j.get("data", {}).get("days", [])}


def parse_chutes(rows: list) -> dict:
    days = defaultdict(float)
    for r in rows:
        days[r["date"]] += n(r.get("total_input_tokens")) + n(r.get("total_output_tokens"))
    return dict(days)


def parse_near(html: str) -> dict:
    m = re.search(r'"daily":\{"start":"(\d{4}-\d{2}-\d{2})","end":"\d{4}-\d{2}-\d{2}","total":\[([\d,\s]*)\]', page_data(html))
    if not m:
        raise ValueError("no daily token series on the NEAR AI stats page")
    start = date.fromisoformat(m.group(1))
    values = [int(v) for v in m.group(2).split(",") if v.strip()]
    return {(start + timedelta(days=i)).isoformat(): float(v) for i, v in enumerate(values)}


def parse_engy(html: str) -> dict:
    found = re.findall(r'"date":"(\d{4}-\d{2}-\d{2})","values":\{[^{}]*\},"total":(\d+)', page_data(html))
    if not found:
        raise ValueError("no daily totals on the Engy usage page")
    return {d: float(t) for d, t in found}


def parse_orbio(html: str) -> dict:
    days = {}
    text = page_data(html)
    for m in re.finditer(r'\{"day":"(\d{4}-\d{2}-\d{2})","models":\[', text):
        # The day's totals follow its models list: find them before the next day starts.
        chunk = text[m.end():m.end() + 6000]
        nxt = chunk.find('{"day":"')
        chunk = chunk[:nxt] if nxt > 0 else chunk
        inp = re.search(r'"inputTokens":"?(\d+)', chunk)
        out = re.search(r'"outputTokens":"?(\d+)', chunk)
        if inp:
            days[m.group(1)] = float(inp.group(1)) + (float(out.group(1)) if out else 0)
    if not days:
        raise ValueError("no daily tokens on the Orbio analytics page")
    return days


def parse_openrouter(html: str) -> dict:
    """Daily tokens from an OpenRouter provider page's chart: each day's models summed."""
    days = {}
    text = page_data(html)
    for m in re.finditer(r'\{"x":"(\d{4}-\d{2}-\d{2}) 00:00:00","ys":(\{[^{}]*\})\}', text):
        days[m.group(1)] = sum(float(v) for v in json.loads(m.group(2)).values())
    if not days:
        raise ValueError("no daily token chart on the OpenRouter provider page")
    return days


def readers(today: date) -> dict:
    """Provider name -> function returning {date: tokens}."""
    rng = {"from": (today - timedelta(days=FETCH_DAYS)).isoformat(), "to": today.isoformat()}
    out: dict[str, Callable[[], dict]] = {
        "Surplus": lambda: parse_surplus(fetch(SURPLUS_URL, rng).json()),
        "AntSeed": lambda: parse_antseed(fetch(ANTSEED_URL, rng).json()),
        "Chutes (SN64)": lambda: parse_chutes(fetch(CHUTES_URL).json()),
        "NEAR AI": lambda: parse_near(fetch(NEAR_URL).text),
        "Engy (SN53)": lambda: parse_engy(fetch(ENGY_URL).text),
        "Orbio": lambda: parse_orbio(fetch(ORBIO_URL).text),
    }
    for name, slug in OPENROUTER_SLUGS.items():
        out[name] = (lambda s=slug: parse_openrouter(fetch(OPENROUTER_URL.format(slug=s)).text))
    return out


def merge(stored: dict, fresh: dict, today: date) -> dict:
    """{date: {provider: tokens}}: fresh figures replace stored ones; only complete days in the window are kept."""
    first = (today - timedelta(days=KEEP_DAYS)).isoformat()
    last = (today - timedelta(days=1)).isoformat()
    days = {d: dict(v) for d, v in stored.items() if first <= d <= last}
    for provider, series in fresh.items():
        for d, tokens in series.items():
            if first <= d <= last and tokens > 0:
                days.setdefault(d, {})[provider] = round(tokens)
    return dict(sorted(days.items()))


def build_metadata(days: dict, read: list, failed: dict, today: date) -> dict:
    latest = max(days) if days else None
    totals = {d: sum(v.values()) for d, v in days.items()}
    return {
        "as_of": today.isoformat(),
        "days": days,
        "latest_day": latest,
        "latest_total": totals.get(latest, 0),
        "providers": {name: {"measure": m, "source": src} for name, (m, src) in PROVIDERS.items()},
        "read": read,
        "failed": failed,
        "source": "https://www.jacobjoseph.net/dashboards/crypto",
    }


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if len(metadata["read"]) < MIN_PROVIDERS_READ:
        problems.append(f"only {len(metadata['read'])} providers read: failed {metadata['failed']}")
    if metadata["latest_total"] < MIN_LATEST_TOTAL:
        problems.append(f"latest day total is only {metadata['latest_total'] / 1e9:.1f}B tokens")
    if stored and shrank(metadata["latest_total"], stored.get("latest_total"), MAX_SHRINKAGE):
        problems.append(f"latest total fell from {stored['latest_total'] / 1e9:.0f}B to {metadata['latest_total'] / 1e9:.0f}B")
    return problems


def build(today: date, stored: Optional[dict], conn) -> tuple:
    fresh, failed = {}, {}
    for name, read in readers(today).items():
        try:
            fresh[name] = read()
        except Exception as err:  # noqa: BLE001 - one source failing must not stop the rest
            failed[name] = f"{type(err).__name__}: {str(err)[:200]}"
            print(f"  {name}: {failed[name]}")
    days = merge((stored or {}).get("days", {}), fresh, today)
    metadata = build_metadata(days, sorted(fresh), failed, today)
    return metadata["latest_total"], metadata


def describe(m: dict) -> str:
    latest = m["days"].get(m["latest_day"], {})
    top = max(latest, key=latest.get) if latest else "none"
    return (f"{m['latest_total'] / 1e12:.2f}T tokens on {m['latest_day']} across {len(latest)} providers "
            f"(largest {top}); {len(m['days'])} days kept; failed: {', '.join(m['failed']) or 'none'}")


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
