import json
from datetime import date
from pathlib import Path

from app import charter_check as cc

TRACKER = {"as_of": "2027-01-02", "charters": [
    {"firm": "Paxos", "entity": "Paxos Trust Company, N.A.", "charter": "conversion", "status": "conditional", "sector": "stablecoins",
     "events": [{"date": "2025-12-12", "what": "Conditional", "url": "https://occ.gov/a"}], "note": ""}]}


def test_apply_updates_adds_and_rejects():
    changes = [
        {"entity": "paxos trust company, n.a.", "charter": "conversion", "status": "approved", "date": "2027-01-01",
         "what": "Final approval", "url": "https://paxos.com/x"},
        {"entity": "New Trust Bank", "firm": "New", "charter": "trust", "status": "filed", "sector": "fintech", "date": "2026-12-30",
         "what": "Application received", "url": "https://occ.gov/b"},
        {"entity": "Bad", "charter": "trust", "status": "maybe", "date": "2020-01-01", "what": "x", "url": "ftp://x"},
    ]
    out, applied, rejected = cc.apply(TRACKER, changes, date(2027, 1, 11))
    assert len(applied) == 2 and len(rejected) == 1 and len(rejected[0]["problems"]) >= 3
    pax = out["charters"][0]
    assert pax["status"] == "approved" and pax["events"][-1]["date"] == "2027-01-01"
    assert out["charters"][1]["sector"] == "fintech" and out["as_of"] == "2027-01-11"
    assert TRACKER["charters"][0]["status"] == "conditional"  # the original is untouched


def test_prompt_lists_tracker():
    text = cc.prompt(TRACKER, date(2027, 1, 11))
    assert "Paxos Trust Company" in text and "2027-01-02" in text and '"changes"' in text


def test_tracker_file_is_valid():
    data = json.loads(cc.TRACKER.read_text())
    assert data["charters"] and all(c["status"] in cc.STATUSES and c["charter"] in cc.CHARTERS for c in data["charters"])
    assert all(e["url"].startswith("https://") for c in data["charters"] for e in c["events"])
    assert len({c["entity"] for c in data["charters"]}) == len(data["charters"])
