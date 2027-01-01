from datetime import date

from app.ingestion import akash_network as ak


def test_combine_and_prices(monkeypatch):
    answers = {
        "provider-graph-data/gpu": {"snapshots": [{"date": "2026-12-30T00:00:00.000Z", "value": 400}, {"date": "2026-12-31T00:00:00.000Z", "value": 417}]},
        "graph-data/activeGPU": {"snapshots": [{"date": "2026-12-31T00:00:00.000Z", "value": 182}, {"date": "2027-01-01T05:26:37.828Z", "value": 180}]},
        "graph-data/dailyUUsdSpent": {"snapshots": [{"date": "2026-12-31T00:00:00.000Z", "value": 8421177638.3}]},
        "gpu-prices": {"models": [
            {"model": "h100", "ram": "80Gi", "interface": "SXM5", "availability": {"total": 56, "available": 12},
             "providerAvailability": {"total": 3}, "price": {"min": 2.56, "max": 3.16, "med": 2.56, "avg": 2.8, "weightedAverage": 2.73}},
            {"model": "pro6000we", "ram": "96Gi", "interface": "PCIe", "availability": {"total": 2, "available": 2}, "price": None}]},
    }
    monkeypatch.setattr(ak, "get_json", lambda url, params=None: answers[url.split("/v1/")[1]])
    value, meta = ak.build(date(2027, 1, 1), {"price_history": {"2026-12-31": {"h100-80Gi-SXM5": 2.7}}}, None)
    assert meta["daily"][1] == {"date": "2026-12-31", "capacity_gpus": 417, "leased_gpus": 182, "spend_usd": 8421.18}
    assert meta["latest"]["date"] == "2026-12-31" and value == 182
    assert [m["model"] for m in meta["models"]] == ["h100"]
    assert meta["price_history"] == {"2026-12-31": {"h100-80Gi-SXM5": 2.7}, "2027-01-01": {"h100-80Gi-SXM5": 2.73}}
    assert ak.find_problems(meta, None) == ["only 3 days of history"]
