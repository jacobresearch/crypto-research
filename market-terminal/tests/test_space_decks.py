"""Space operating metrics and optional reconciliation to private source documents."""
import json
import os
from pathlib import Path

import pytest

from app.space_decks import build, rocket


# A frozen copy through Q3 2026; tests/test_dashboard_updates.py checks the live file.
DATA = json.loads((Path(__file__).parent / "fixtures/quarterly/space/history.json").read_text())
QUARTERS = [f"{year}-Q{q}" for year in range(2023, 2027) for q in range(1, 5) if (year, q) <= (2026, 3)]


def test_periods_and_reconciliation():
    for ticker in ["IRDM", "RKLB"]:
        assert [r["q"] for r in DATA[ticker]] == QUARTERS
    for r in DATA["IRDM"]:
        assert r["voice_k"] + r["iot_k"] < r["total_k"]
        assert 0 < r["iot_arpu"] < 100
    for r in DATA["RKLB"]:
        assert r["launch"] + r["systems"] == pytest.approx(r["total"], abs=0.11)
    # Rocket Lab Q3 2026 investor presentation, slide 6.
    assert [r["launch"] for r in DATA["RKLB"][-5:]] == [509.7, 475.6, 921.4, 940.2, 1848.3]


def test_segment_order_date_and_units():
    text = ("Backlog was $700 million as of March 31, 2024, of which $200 million is related to "
            "Space Systems and $500 million is related to Launch Services")
    assert rocket(text, "2024-Q1")["launch"] == 500
    for bad in [text.replace("$700", "$701"), text.replace("million", "billion"),
                text.replace("March 31", "April 1"), text.replace("Space Systems", "Launch")]:
        with pytest.raises(ValueError):
            rocket(bad, "2024-Q1")


def test_spacex_windows():
    rows = DATA["starlink"]
    assert [r["q"] for r in rows] == QUARTERS[8:]
    assert [r["subscribers"] for r in rows] == [5, 6, 7.2, 8.9, 10.3, 12, 13.6]
    assert [r["connectivity"] for r in rows if "connectivity" in r] == [3257, 4291, 5248]
    for r in rows[-3:]:
        assert r["enterprise"] + r["consumer"] == r["connectivity"]
    assert sum(r["connectivity"] for r in rows[-3:]) == 12796
    for r in DATA["annual"]:
        assert r["customer"] + r["internal"] == r["falcon"]
    for r in DATA["nine"]:
        assert r["customer"] + r["internal"] == r["launches"]
    assert [r["launches"] for r in DATA["nine"]] == [128, 113]


def test_planet_reporting_dates_and_revisions():
    rows = DATA["PL"]
    assert [r["end"] for r in rows] == [f"{y}-{d}" for y in range(2023, 2027)
                                       for d in ("01-31", "04-30", "07-31", "10-31")]
    assert all(90 <= r["acv_pct"] <= 100 for r in rows)
    assert all("backlog_k" not in r for r in rows[:4])
    for r in rows[4:]:
        assert r["rpo_k"] + r["cancel_k"] == r["backlog_k"]
        assert 0 <= r["within12"] <= r["within24"] <= 100
    jan = rows[8]
    assert jan["original"]["backlog_k"] == 498458
    assert jan["backlog_k"] == 503749
    assert jan["revised_source"] == rows[9]["url"] != jan["url"]


@pytest.mark.skipif(not os.getenv("SPACE_DECK_DIR"), reason="Requires local filings archive")
def test_documents():
    assert build(Path(os.environ["SPACE_DECK_DIR"])) == DATA
