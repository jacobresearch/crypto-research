"""Energy snapshot integrity and optional source-level reconciliation."""
import json
import os
from pathlib import Path

import pytest

from app.energy_decks import capacity_sites, build, gev_rows, storage_rows


# A frozen copy through Q3 2026; tests/test_dashboard_updates.py checks the live file.
ARCHIVE = json.loads((Path(__file__).parent / "fixtures/quarterly/energy/history.json").read_text())


def test_coverage_and_units():
    rows = ARCHIVE["quarters"]
    assert [r["q"] for r in rows] == [f"{y}-Q{q}" for y in range(2023, 2027)
                                       for q in range(1, 5) if (y, q) <= (2026, 3)]
    for row in rows:
        assert row["deck"] in ARCHIVE["sources"]
        assert row["storage"]["url"].startswith("https://www.sec.gov/Archives/edgar/data/1318605/")
        assert row["storage"]["unit"] == ("MWh" if row["q"] <= "2024-Q1" else "GWh")
        assert ("wind_orders_gw" in row) == (row["q"] != "2023-Q1")
    assert rows[4]["wind_deck"] == "04232025"
    assert rows[4]["wind_orders_gw"] == 0.7
    assert rows[-1]["grid_backlog_m"] == 42204
    assert rows[-1]["grid_orders_m"] == 4826
    assert rows[-1]["gas_orders_gw"] == 16.6
    assert rows[-1]["gas_sales_gw"] == 5.3
    assert sum(r["storage"]["gwh"] for r in rows[-4:]) == pytest.approx(50.2)
    assert sum(ARCHIVE["megapack"]["annual_gwh"].values()) == 110


def test_quarterly_columns_exclude_ytd():
    labels = "3Q'25 3Q'26 3Q'25 YTD 3Q'26 YTD"
    table = (f"Unit metrics: orders and sales Orders {labels} Gas Turbines (GW)-d) 7.4 16.6 19.6 36.7 "
             f"Wind Turbines and Repower (GW)-c),-d) 0.9 1.5 2.7 2.7 Sales {labels} "
             "Gas Turbines (GW)-d) 4.0 5.3 12.2 12.8 Wind Turbines and Repower (GW)-c),-d) 2.1 2.1 5.1 4.0")
    grid = (f"Electrification: key performance metrics Orders ($M) {labels} Equipment 4,468 4,826 10,023 16,915 "
            "RPO ($M) 3Q'25 3Q'26 y/y % Equipment 26,455 42,204 60 %")
    values = dict(gev_rows(table, grid))
    assert values["2026-Q3"]["gas_orders_gw"] == 16.6
    assert values["2026-Q3"]["wind_sales_gw"] == 2.1
    assert values["2025-Q3"]["grid_orders_m"] == 4468
    with pytest.raises(ValueError):
        list(gev_rows(table, grid.replace("3Q", "2Q")))
    with pytest.raises(ValueError):
        list(gev_rows(table.replace("GW", "MW"), grid))


def test_tesla_early_units_and_dates():
    text = ("Q1-2023 Q2-2023 Q3-2023 Q4-2023 Q1-2024 YoY Model 3/Y production "
            "Storage deployed (MWh) 3,889 3,653 3,980 3,202 4,053 4%")
    assert list(storage_rows(text, "2024-Q1"))[-1] == ("2024-Q1", 4.053, "MWh")
    with pytest.raises(ValueError):
        list(storage_rows(text.replace("Q3-2023", "Q4-2023"), "2024-Q1"))
    with pytest.raises(ValueError):
        list(storage_rows(text.replace("MWh", "MW"), "2024-Q1"))


def test_local_presentations():
    if "ENERGY_DECK_DIR" not in os.environ:
        pytest.skip("Set ENERGY_DECK_DIR to reconcile private investor presentations")
    assert build(Path(os.environ["ENERGY_DECK_DIR"])) == ARCHIVE


def test_megapack_sites_under_construction_are_left_out():
    table = ("Installed Annual Manufacturing Capacity Region Energy Generation and Storage California Megapack 40 GWh Production "
             "Nevada Powerwall >6 GWh Production Shanghai Megapack 20 GWh Production Texas Megapack - Construction Robotics ")
    assert capacity_sites(table) == {"California": 40, "Shanghai": 20}
    assert capacity_sites(table.replace("- Construction", "50 GWh Production"))["Texas"] == 50
    for bad in (table.replace("- Construction", "- Paused"), table.replace("40 GWh", ">40 GWh"), table.replace("Texas", "Shanghai")):
        with pytest.raises(ValueError):
            capacity_sites(bad)
