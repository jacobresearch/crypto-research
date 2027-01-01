"""Helium Mobile from the network's own tables: what carriers pay, and what hotspots earn.

Helium publishes its Mobile network records as public Apache Iceberg tables (no account,
no key; reads are free). We read three of them and keep daily totals:

- data_transfer.burned_sessions: each hotspot's Data Credit burn for the data it carried.
  Data Credits are fixed at US$0.00001 each, so num_dcs x 0.00001 is what carriers and
  other payers spent, in dollars. We also sum the bytes and count the payers and hotspots.
- rewards.data_transfer: HNT paid to hotspots for carrying that data (amounts in bones,
  1 HNT = 10^8 bones). Only periods from February 2025 are kept: before HIP-138 the same
  column held MOBILE tokens, which are a different unit, so earlier months stay blank.
- hotspots.heartbeats: validated hotspot check-ins. Distinct hotspots on a day = hotspots
  active that day. This table is large, so we count the last 30 days one by one and, for
  history, the last day of each month only (labelled as such; nothing is filled in).

Rewards are valued in US$ at each day's HNT price (DefiLlama, free).

The first runs backfill a few months at a time (BACKFILL_MONTHS); every run re-reads the
current and previous month, because late records keep arriving.

Source: https://docs.helium.com/network-data/mobile-network-data/
Confidence: class A (the network's own published records).

    python -m app.ingestion.helium_network                     # update the signal
    python -m app.ingestion.helium_network --preview out.json  # no database
"""
import calendar
import time
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Optional

from app.ingestion.agentic import get_json, run

SIGNAL_NAME = "helium_network"
SOURCE = "https://docs.helium.com/network-data/mobile-network-data/"
CATALOG = {
    "type": "rest",
    "uri": "https://catalog.mobile.helium.io/api/catalog",
    "warehouse": "mobile",
    "s3.endpoint": "https://helium.io",
    "s3.region": "us-east-1",
    "s3.path-style-access": "false",
    "s3.force-virtual-addressing": "true",
    "s3.access-key-id": "anonymous",
    "s3.secret-access-key": "anonymous",
}
USD_PER_DC = 0.00001
BONES_PER_HNT = 10 ** 8
BURNS_FROM = date(2023, 4, 1)      # first month in burned_sessions
REWARDS_FROM = date(2025, 2, 1)    # rewards in HNT (HIP-138); earlier rows are MOBILE
HEARTBEATS_FROM = date(2023, 10, 1)
BACKFILL_MONTHS = 6                # past months read per run, beyond the current two
RECENT_DAYS = 30                   # heartbeat days counted one by one
MAX_HEARTBEAT_SCANS = 12           # heartbeat days read per run
PRICE_URL = "https://coins.llama.fi/chart/coingecko:helium"
CATALOG_PAUSE = 2                  # seconds between table scans; the catalog is rate-limited


# --- dates ---------------------------------------------------------------------------

def month_start(d: date) -> date:
    return d.replace(day=1)


def next_month(d: date) -> date:
    return (d.replace(day=28) + timedelta(days=4)).replace(day=1)


def month_end(d: date) -> date:
    return d.replace(day=calendar.monthrange(d.year, d.month)[1])


def months_between(first: date, last: date) -> list:
    out, m = [], month_start(first)
    while m <= last:
        out.append(m)
        m = next_month(m)
    return out


def stamp(d: date) -> str:
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc).isoformat()


def months_to_read(first: date, today: date, done: set, limit: int = BACKFILL_MONTHS) -> list:
    """Current and previous month always; then the latest months not yet complete, up to `limit`."""
    current = month_start(today)
    previous = month_start(current - timedelta(days=1))
    fresh = [m for m in (previous, current) if m >= month_start(first)]
    older = [m for m in months_between(first, previous - timedelta(days=1))
             if m.isoformat()[:7] not in done]
    return sorted(set(fresh + older[-limit:]))


def heartbeat_days(today: date, done: set, limit: Optional[int] = None) -> list:
    """Days still to count: the last RECENT_DAYS finished days, then month-ends, newest first."""
    yesterday = today - timedelta(days=1)
    recent = [yesterday - timedelta(days=i) for i in range(RECENT_DAYS)]
    ends = [month_end(m) for m in months_between(HEARTBEATS_FROM, today) if month_end(m) < today]
    wanted = [d for d in recent + sorted(ends, reverse=True) if d.isoformat() not in done]
    seen, out = set(), []
    for d in wanted:
        if d not in seen:
            seen.add(d)
            out.append(d)
    return out[:limit or MAX_HEARTBEAT_SCANS]


# --- reading the tables --------------------------------------------------------------

def open_catalog():
    from pyiceberg.catalog import load_catalog
    return load_catalog("mobile", **CATALOG)


def scan(catalog, table: str, column: str, start: date, end: date, fields: tuple, attempts: int = 3):
    """Rows of `table` with start <= column < end, only `fields`, as a pyarrow table."""
    from pyiceberg.expressions import And, GreaterThanOrEqual, LessThan
    for attempt in range(1, attempts + 1):
        try:
            time.sleep(CATALOG_PAUSE)
            t = catalog.load_table(table)
            where = And(GreaterThanOrEqual(column, stamp(start)), LessThan(column, stamp(end)))
            return t.scan(row_filter=where, selected_fields=fields).to_arrow()
        except Exception:
            if attempt == attempts:
                raise
            time.sleep(15 * attempt)


def by_day(rows, time_column: str, sums: dict, distinct: dict) -> dict:
    """{day: {name: total}} from a pyarrow table. `sums`/`distinct` map output name -> column."""
    import pyarrow.compute as pc
    if rows.num_rows == 0:
        return {}
    days = pc.strftime(rows[time_column], format="%Y-%m-%d", locale="C")
    rows = rows.append_column("day", days)
    aggs = [(c, "sum") for c in sums.values()] + [(c, "count_distinct") for c in distinct.values()]
    grouped = rows.group_by("day").aggregate(aggs).to_pylist()
    out = {}
    for g in grouped:
        out[g["day"]] = {**{k: int(g[f"{c}_sum"] or 0) for k, c in sums.items()},
                         **{k: int(g[f"{c}_count_distinct"] or 0) for k, c in distinct.items()}}
    return out


def read_burns(catalog, month: date) -> dict:
    rows = scan(catalog, "data_transfer.burned_sessions", "burn_timestamp", month, next_month(month),
                ("pub_key", "payer", "num_dcs", "rewardable_bytes", "upload_bytes", "download_bytes", "burn_timestamp"))
    days = by_day(rows, "burn_timestamp",
                  {"dcs": "num_dcs", "rewardable_bytes": "rewardable_bytes", "upload_bytes": "upload_bytes",
                   "download_bytes": "download_bytes"},
                  {"hotspots": "pub_key", "payers": "payer"})
    return {d: {"burn_usd": round(v["dcs"] * USD_PER_DC, 2),
                "data_tb": round((v["upload_bytes"] + v["download_bytes"]) / 1e12, 3),
                "rewardable_tb": round(v["rewardable_bytes"] / 1e12, 3),
                "hotspots_carrying_data": v["hotspots"], "payers": v["payers"]} for d, v in days.items()}


def read_rewards(catalog, month: date) -> dict:
    rows = scan(catalog, "rewards.data_transfer", "start_period", month, next_month(month),
                ("hotspot_key", "dc_transfer_reward", "start_period"))
    days = by_day(rows, "start_period", {"bones": "dc_transfer_reward"}, {"hotspots": "hotspot_key"})
    return {d: {"reward_hnt": round(v["bones"] / BONES_PER_HNT, 2), "hotspots_rewarded": v["hotspots"]}
            for d, v in days.items()}


def read_active(catalog, day: date) -> Optional[int]:
    import pyarrow.compute as pc
    rows = scan(catalog, "hotspots.heartbeats", "received_timestamp", day, day + timedelta(days=1),
                ("hotspot_pubkey",))
    return int(pc.count_distinct(rows["hotspot_pubkey"]).as_py()) if rows.num_rows else None


def hnt_prices(first: date, last: date) -> dict:
    """{day: US$} from DefiLlama's daily chart; empty if the request fails."""
    span = (last - first).days + 1
    try:
        found = get_json(PRICE_URL, params={"start": int(datetime(first.year, first.month, first.day,
                                                                   tzinfo=timezone.utc).timestamp()),
                                            "span": span, "period": "1d"}, attempts=2)
    except Exception:
        return {}
    points = ((found.get("coins") or {}).get("coingecko:helium") or {}).get("prices") or []
    # Points sit a few seconds either side of midnight UTC; round to the nearest day.
    return {datetime.fromtimestamp(p["timestamp"] + 43_200, tz=timezone.utc).date().isoformat(): p["price"]
            for p in points}


# --- putting it together -------------------------------------------------------------

def monthly(daily: dict, today: date) -> list:
    """Totals per month; a month's row lists how many days had records, so gaps show."""
    out = {}
    for d, v in daily.items():
        m = out.setdefault(d[:7], {"month": d[:7], "days": 0, "burn_usd": None, "data_tb": None,
                                   "reward_hnt": None, "reward_usd": None})
        m["days"] += 1
        if v.get("reward_hnt") is not None and v.get("reward_usd") is None:
            m["unpriced_days"] = m.get("unpriced_days", 0) + 1
        for k in ("burn_usd", "data_tb", "reward_hnt", "reward_usd"):
            if v.get(k) is not None:
                m[k] = round((m[k] or 0) + v[k], 3)
    current = today.isoformat()[:7]
    for m in out.values():
        m["complete"] = m["month"] < current
        if m.get("unpriced_days"):
            m["reward_usd"] = None    # a part-priced month would understate rewards
    return [out[k] for k in sorted(out)]


def build(today: date, stored: Optional[dict], conn, catalog_factory: Callable = open_catalog,
          prices: Callable = hnt_prices) -> tuple:
    stored = stored or {}
    daily = {d: dict(v) for d, v in (stored.get("daily") or {}).items()}
    active = dict(stored.get("active_hotspots") or {})
    done_burns = set(stored.get("months_read", {}).get("burns", []))
    done_rewards = set(stored.get("months_read", {}).get("rewards", []))
    catalog = catalog_factory()
    failures = []

    burn_months = months_to_read(BURNS_FROM, today, done_burns)
    for m in burn_months:
        try:
            for d, v in read_burns(catalog, m).items():
                daily.setdefault(d, {}).update(v)
            if next_month(m) <= month_start(today - timedelta(days=31)):
                done_burns.add(m.isoformat()[:7])
        except Exception as e:
            failures.append(f"burned_sessions {m:%Y-%m}: {type(e).__name__}")

    reward_months = months_to_read(REWARDS_FROM, today, done_rewards)
    for m in reward_months:
        try:
            found = read_rewards(catalog, m)
            if found:
                quotes = prices(m, min(month_end(m), today))
                for d, v in found.items():
                    p = quotes.get(d)
                    v["reward_usd"] = round(v["reward_hnt"] * p, 2) if p else None
                    daily.setdefault(d, {}).update(v)
            if next_month(m) <= month_start(today - timedelta(days=31)):
                done_rewards.add(m.isoformat()[:7])
        except Exception as e:
            failures.append(f"rewards {m:%Y-%m}: {type(e).__name__}")

    for d in heartbeat_days(today, set(active)):
        try:
            n = read_active(catalog, d)
            if n:
                active[d.isoformat()] = n
        except Exception as e:
            failures.append(f"heartbeats {d}: {type(e).__name__}")

    daily = {d: daily[d] for d in sorted(daily) if d < today.isoformat()}
    last_year = [v for d, v in daily.items() if d >= (today - timedelta(days=365)).isoformat()]
    totals = {k: round(sum(v.get(k) or 0 for v in last_year), 2) for k in ("burn_usd", "reward_hnt", "reward_usd", "data_tb")}
    totals["days"] = len(last_year)
    totals["unpriced_days"] = sum(1 for v in last_year if v.get("reward_hnt") is not None and v.get("reward_usd") is None)
    if totals["unpriced_days"]:
        totals["reward_usd"] = None
    month_ends = {d: n for d, n in active.items() if date.fromisoformat(d) == month_end(date.fromisoformat(d))}
    metadata = {
        "as_of": today.isoformat(),
        "network": "Helium Mobile",
        "daily": daily,
        "monthly": monthly(daily, today),
        "last_365d": totals,
        "active_hotspots": dict(sorted(active.items())),
        "active_hotspots_month_end": dict(sorted(month_ends.items())),
        "months_read": {"burns": sorted(done_burns), "rewards": sorted(done_rewards)},
        "notes": {
            "burn_usd": "Data Credits burnt for data carried, at the fixed US$0.00001 per Data Credit",
            "reward_hnt": "HNT paid to hotspots for data transfer; periods before Feb 2025 were paid in MOBILE and are left out",
            "active_hotspots": "distinct hotspots with a validated heartbeat that day (UTC); history is the last day of each month only",
        },
        "confidence": "A",
        "source": SOURCE,
        "failures": failures,
    }
    return totals["burn_usd"], metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if not metadata["daily"]:
        problems.append("no daily rows read from Helium's tables")
    if metadata["failures"] and len(metadata["failures"]) > 3:
        problems.append(f"{len(metadata['failures'])} table reads failed: " + "; ".join(metadata["failures"][:3]))
    if stored and len(metadata["daily"]) < len(stored.get("daily") or {}):
        problems.append("fewer days than the stored row")
    return problems


def describe(m: dict) -> str:
    t = m["last_365d"]
    latest = max(m["active_hotspots"].items()) if m["active_hotspots"] else None
    hotspots = f"; {latest[1]:,} hotspots active on {latest[0]}" if latest else ""
    usd = f"${t['reward_usd'] / 1e6:.2f}M" if t["reward_usd"] is not None else f"{t['unpriced_days']} days unpriced"
    return (f"{SIGNAL_NAME}: past 365 days burn ${t['burn_usd'] / 1e6:.2f}M vs data-transfer rewards "
            f"{t['reward_hnt']:,.0f} HNT ({usd}){hotspots}")


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
