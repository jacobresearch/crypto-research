"""Helium import against a local Iceberg catalog built with Helium's published column names."""
from datetime import date, datetime, timezone

import pytest

pa = pytest.importorskip("pyarrow")
pytest.importorskip("pyiceberg")

from app.ingestion import helium_network as h  # noqa: E402


def ts(y, m, d, hour=12):
    return datetime(y, m, d, hour, tzinfo=timezone.utc)


TZ = pa.timestamp("us", tz="UTC")


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    from pyiceberg.catalog.sql import SqlCatalog
    monkeypatch.setattr(h, "CATALOG_PAUSE", 0)
    monkeypatch.setattr(h, "MAX_HEARTBEAT_SCANS", 40)
    cat = SqlCatalog("mobile", uri=f"sqlite:///{tmp_path}/c.db", warehouse=f"file://{tmp_path}")
    for ns in ("data_transfer", "rewards", "hotspots"):
        cat.create_namespace(ns)

    burns = pa.table({
        "pub_key": ["a", "b", "a"], "payer": ["carrier1", "carrier1", "carrier2"],
        "num_dcs": pa.array([100_000, 50_000, 10_000], pa.int64()),
        "rewardable_bytes": pa.array([2 * 10**12, 10**12, 0], pa.int64()),
        "upload_bytes": pa.array([10**12, 0, 0], pa.int64()),
        "download_bytes": pa.array([10**12, 10**12, 5 * 10**11], pa.int64()),
        "burn_timestamp": pa.array([ts(2026, 12, 1), ts(2026, 12, 1, 20), ts(2026, 12, 2)], TZ),
    })
    t = cat.create_table("data_transfer.burned_sessions", schema=burns.schema)
    t.append(burns)

    rewards = pa.table({
        "hotspot_key": ["a", "b", "a"],
        "dc_transfer_reward": pa.array([3 * 10**8, 10**8, 10**8], pa.int64()),
        "start_period": pa.array([ts(2026, 12, 1, 0), ts(2026, 12, 1, 0), ts(2026, 12, 2, 0)], TZ),
    })
    cat.create_table("rewards.data_transfer", schema=rewards.schema).append(rewards)

    beats = pa.table({
        "hotspot_pubkey": ["a", "a", "b", "c"],
        "received_timestamp": pa.array([ts(2026, 12, 31, 1), ts(2026, 12, 31, 5), ts(2026, 12, 31, 9),
                                        ts(2026, 11, 30)], TZ),
    })
    cat.create_table("hotspots.heartbeats", schema=beats.schema).append(beats)
    return cat


def test_daily_totals_and_units(catalog):
    value, m = h.build(date(2027, 1, 1), None, None, catalog_factory=lambda: catalog,
                       prices=lambda first, last: {"2026-12-01": 2.0})
    d1, d2 = m["daily"]["2026-12-01"], m["daily"]["2026-12-02"]
    assert d1["burn_usd"] == 1.5                      # 150,000 Data Credits x $0.00001
    assert d1["data_tb"] == 3.0 and d1["rewardable_tb"] == 3.0
    assert d1["hotspots_carrying_data"] == 2 and d1["payers"] == 1
    assert d1["reward_hnt"] == 4.0 and d1["reward_usd"] == 8.0
    assert d2["reward_usd"] is None                   # no price that day: left blank
    assert m["active_hotspots"]["2026-12-31"] == 2
    assert m["active_hotspots_month_end"]["2026-11-30"] == 1
    assert value == m["last_365d"]["burn_usd"] == 1.6
    assert m["failures"] == []


def test_months_to_read_backfills_newest_first():
    done = {"2026-10"}
    got = h.months_to_read(date(2023, 4, 1), date(2027, 1, 15), done, limit=2)
    assert [m.isoformat()[:7] for m in got] == ["2026-09", "2026-11", "2026-12", "2027-01"]


def test_heartbeat_days_skip_counted_and_cap():
    days = h.heartbeat_days(date(2027, 1, 1), {"2026-12-31"}, limit=3)
    assert [d.isoformat() for d in days] == ["2026-12-30", "2026-12-29", "2026-12-28"]


def test_rewards_before_hnt_are_not_read():
    got = h.months_to_read(h.REWARDS_FROM, date(2025, 3, 10), set())
    assert min(got) == date(2025, 2, 1)


def test_stored_months_are_kept(catalog):
    stored = {"daily": {"2024-05-03": {"burn_usd": 9.0}}, "active_hotspots": {"2024-05-31": 7},
              "months_read": {"burns": ["2024-05"], "rewards": []}}
    _, m = h.build(date(2027, 1, 1), stored, None, catalog_factory=lambda: catalog, prices=lambda a, b: {})
    assert m["daily"]["2024-05-03"]["burn_usd"] == 9.0
    assert "2024-05" in m["months_read"]["burns"]
    assert m["active_hotspots"]["2024-05-31"] == 7


# --- GEODNET home-page figures ---------------------------------------------------------
from app.ingestion import geodnet_network as g  # noqa: E402

PAGE = """<html><body><script>var x="99 Countries";</script>
<div>Live network data</div><div><div>22,334</div><p>Base stations</p></div>
<div><div>179</div><p>Countries</p></div><div><div>398,659</div><p>Usage (GB)</p></div>
<div><div>$10.83M</div><p>ARR data revenue</p></div></body></html>"""


def test_geodnet_reads_live_figures():
    assert g.read_figures(PAGE) == {"stations": 22334, "countries": 179, "usage_gb": 398659, "arr_usd_m": 10.83}


def test_geodnet_keeps_history_and_derives():
    stored = {"history": {"2026-12-29": {"stations": 22300, "usage_gb": 396659}}, "latest": {"stations": 22300}}
    _, m = g.build(date(2026, 12, 31), stored, None, fetch=lambda: PAGE)
    assert list(m["history"]) == ["2026-12-29", "2026-12-31"]
    assert m["derived"]["2026-12-31"] == {"arr_per_station_usd": 484.91, "gb_per_day": 1000.0}
    assert g.find_problems(m, stored) == []


def test_geodnet_unreadable_page_is_flagged_not_filled():
    _, m = g.build(date(2026, 12, 31), {"history": {"2026-12-30": {"stations": 1}}}, None, fetch=lambda: "<p>new layout</p>")
    assert "2026-12-31" not in m["history"]
    assert g.find_problems(m, None)
