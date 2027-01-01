"""Validate operating data with and without the private source archive."""
import json
import os
from pathlib import Path

import pytest

from app.energy_supply import build, nuclear, uranium, demand

# A frozen copy through Q3 2026; tests/test_dashboard_updates.py checks the live file.
ARCHIVE = json.loads((Path(__file__).parent / "fixtures/quarterly/energy/supply.json").read_text())


def test_reported_quarters():
    rows = ARCHIVE["quarters"]
    assert [r["q"] for r in rows] == [f"{year}-Q{q}" for year in range(2023, 2027)
                                      for q in range(1, 5) if (year, q) < (2026, 4)]
    assert len({r["constellation"] for r in rows}) == len({r["cameco"] for r in rows}) == 15
    for row in rows:
        assert row["constellation"].startswith("https://www.sec.gov/Archives/edgar/data/1868275/")
        assert "#page=" in row["cameco"]
        assert 90 <= row["factor"] <= 100
        assert row["gwh"] > 0 and min(row["other"], row["refuel"], row["production"], row["sales"]) >= 0
    assert rows[-1]["gwh"] == 46677
    assert rows[-1]["factor"] == 97.2
    assert rows[-1]["other"] == 6
    assert sum(r["production"] for r in rows[-4:]) == pytest.approx(19.6)
    assert sum(r["sales"] for r in rows[-4:]) == pytest.approx(31.7)


def test_quarterly_vs_full_year():
    text = ("Uranium THREE MONTHS ENDED DECEMBER 31 HIGHLIGHTS 2025 2024 CHANGE "
            "Production volume (million lb) 6.0 6.1 (2)% Sales volume (million lb) 11.2 12.8 (12)%")
    assert uranium(text, 2025, 4) == ((6.0, 6.1), (11.2, 12.8))
    for bad in [text.replace("THREE", "TWELVE"), text.replace("lb", "kgU"), text.replace("2025", "2026")]:
        with pytest.raises(ValueError):
            uranium(bad, 2025, 4)


def test_capacity_factor_and_outage_periods():
    summary = ("Nuclear Operations: fleet produced 45,459 gigawatt-hours (GWhs) in the fourth quarter of 2025. "
               "Excluding Salem and STP, our nuclear plants at ownership achieved a capacity factor of "
               "93.1% and 94.8% for the fourth quarter of 2025 and 2024. "
               "There were 63 planned refueling outage days in the fourth quarter of 2025. "
               "There were 30 non-refueling outage days in the fourth quarter of 2025.")
    assert nuclear(summary, 2025, 4) == dict(gwh=45459, factor=93.1, refuel=63, other=30)
    with pytest.raises(ValueError):
        nuclear(summary, 2024, 4)


def test_metered_coverage_and_rounding():
    rows = ARCHIVE["ireland"]
    assert [r["year"] for r in rows] == list(range(2015, 2026))
    for r in rows:
        assert len(r["quarter_gwh"]) == 4
        assert abs(sum(r["quarter_gwh"]) - r["centre_gwh"]) <= 2
    assert rows[-1]["centre_gwh"] == 7663
    assert sum(rows[-1]["quarter_gwh"]) == 7662
    assert round(100 * (7663 - 1240) / (32986 - 24600)) == 77
    html = ("<table><caption>Table 1 (GWh)</caption><tr><td>2025</td><td>7663</td><td>25324</td>"
            "<td>32986</td><td>23</td></tr></table><table><caption>Table 2 (GWh)</caption>"
            "<tr><td>2025</td><td>1821</td><td>1894</td><td>1956</td><td>1991</td><td>7663</td></tr></table>")
    assert demand(html) == rows[-1:]
    with pytest.raises(ValueError):
        demand(html.replace("1821", "821"))


def test_full_archive():
    if "ENERGY_SUPPLY_DIR" not in os.environ:
        pytest.skip("Set ENERGY_SUPPLY_DIR to reconcile private documents")
    assert build(Path(os.environ["ENERGY_SUPPLY_DIR"])) == ARCHIVE
