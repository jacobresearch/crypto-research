from datetime import date

from app.ingestion import bitcoin_network as bn
from app.ingestion import hyperliquid_markets as hl
from app.ingestion import protocol_revenue as pr
from app.ingestion import strategy_bitcoin as sb


def test_difficulty_in_effect_and_year_starts():
    # mempool rows: [time, height, difficulty, ratio]; 2025-12-20 and 2026-01-10 adjustments
    rows = [[1766188800, 1, 150e12, 1.0], [1768003200, 2, 140e12, 0.93], [1230940800, 0, 1, 1]]
    adjs = bn.adjustments(rows)
    assert adjs[0][0] == "2009-01-03"
    assert bn.in_effect(adjs, "2026-01-01") == 150e12
    assert bn.year_starts(adjs, date(2026, 3, 1))["2026"] == 150.0
    ends = bn.month_ends(adjs, date(2026, 1, 20))
    assert ends["2026-01"] == 140.0 and ends["2025-12"] == 150.0


def test_monthly_sums():
    rows = [{"date": "2026-01-01", "transactions": 10, "fees_usd": 2, "revenue_usd": 100},
            {"date": "2026-01-02", "transactions": 20, "fees_usd": 4, "revenue_usd": 100}]
    assert bn.monthly(rows)["2026-01"] == {"days": 2, "transactions": 30, "fees_usd": 6, "revenue_usd": 200}


def test_protocol_months_and_year():
    days = {"2025-12-31": 5.0, "2026-01-01": 1.0, "2026-01-02": 2.0}
    assert pr.by_month(days, date(2026, 1, 5)) == {"2025-12": 5.0, "2026-01": 3.0}
    assert pr.last_year(days, date(2026, 1, 2)) == 6.0


def test_hyperliquid_deployers_skip_native():
    assert hl.deployers([None, {"name": "xyz", "fullName": "XYZ"}]) == [{"name": "xyz", "full_name": "XYZ"}]


def test_strategy_quarters_and_q4_calculated():
    rows = [
        {"start": "2025-04-01", "end": "2025-06-30", "val": 14.0e9, "filed": "2025-08-01", "form": "10-Q"},
        {"start": "2025-01-01", "end": "2025-09-30", "val": 12.0e9, "filed": "2025-11-01", "form": "10-Q"},
        {"start": "2025-01-01", "end": "2025-12-31", "val": -5.4e9, "filed": "2026-02-01", "form": "10-K"},
        {"start": "2024-01-01", "end": "2024-03-31", "val": 1e9, "filed": "2024-05-01"},
    ]
    qs = sb.quarters(rows)
    assert [q["quarter"] for q in qs] == ["2025-Q2", "2025-Q4"]
    assert qs[1]["usd_bn"] == -17.4 and qs[1]["calculated"]
    assert sb.quarter_end_after("2026-09-30") == "2026-12-31"
    assert sb.quarter_end_after("2026-12-31") == "2027-03-31"


def test_early_difficulty_not_rounded_to_zero():
    assert bn.trillions(1.18) == 1.18e-12


def test_stable_value_tokens():
    from app.ingestion.token_returns import stable_value
    assert stable_value(1.0, 1.006) and stable_value(1.05, 1.10)
    assert not stable_value(1.0, 1.5) and not stable_value(25.4, 70.0)


def test_strategy_pools_concepts():
    facts = {"facts": {"us-gaap": {"CryptoAssetUnrealizedGainLossOperating": {"units": {"USD": [{"start": "2026-04-01", "end": "2026-06-30", "val": -8.3e9, "filed": "2026-08-03"}]}},
                                   "CryptoAssetRealizedGainLoss": {"units": {"USD": [{"start": "2026-01-01", "end": "2026-03-31", "val": 1, "filed": "x"}]}}},
                       "mstr": {"UnrealizedLossGainOnDigitalAssets": {"units": {"USD": [{"start": "2026-01-01", "end": "2026-03-31", "val": -14.5e9, "filed": "2026-05-01"}]}}}}}
    used, rows = sb.gain_entries(facts)
    assert sorted(used) == ["mstr:UnrealizedLossGainOnDigitalAssets", "us-gaap:CryptoAssetUnrealizedGainLossOperating"]
    assert [q["quarter"] for q in sb.quarters(rows)] == ["2026-Q1", "2026-Q2"]


def test_depin_network_shape(monkeypatch):
    from app.ingestion import depin_robotics as dr
    calls = []

    def fake(url, params=None, attempts=3):
        calls.append(url)
        return {"totalDataChart": [[1798761600, 100.0]]}  # 2027-01-01
    monkeypatch.setattr(dr, "get_json", fake)
    n = dr.network("geodnet", date(2027, 1, 2))
    assert n["monthly"]["fees"] == {"2027-01": 100.0} and n["monthly"]["incentives"] == {"2027-01": 100.0}
    assert any("/summary/incentives/geodnet" in c for c in calls)


def test_depin_markets_resolves_by_symbol_and_rank(monkeypatch):
    from app.ingestion import depin_markets as dm
    monkeypatch.setattr(dm.time, "sleep", lambda s: None)

    def fake(path, params):
        if path == "/search":
            return {"coins": [{"id": "grass-2", "symbol": "GRASS", "market_cap_rank": 10149},
                              {"id": "grass", "symbol": "GRASS", "market_cap_rank": 126},
                              {"id": "touch-grass", "symbol": "TOUCHGRASS", "market_cap_rank": 1}]}
        return []
    monkeypatch.setattr(dm, "get", fake)
    assert dm.resolve("grass", "GRASS", {}) == "grass"
    assert dm.resolve("grass", "GRASS", {"GRASS": "kept"}) == "kept"
    r = dm.row({"id": "grass", "market_cap": 500e6, "fully_diluted_valuation": 2e9, "circulating_supply": 250, "total_supply": 1000},
               dm.NETWORKS[1])
    assert r["circulating_share"] == 0.25 and r["name"] == "Grass"
