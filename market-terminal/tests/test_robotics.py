import unittest
from datetime import date

from app.ingestion import comtrade_robots as ct
from app.ingestion import jara_robots as jara

TODAY = date(2026, 12, 30)


class Jara(unittest.TestCase):
    def quarter(self, orders=60_000, production=50_000, domestic=9_000, export=41_000):
        return {"orders_units": orders, "production_units": production, "domestic_units": domestic,
                "export_units": export, "shipments_units": domestic + export, "shipments_yen_m": 250_000.0}

    def test_derived_measures(self):
        m = jara.build_metadata({"2026-Q3": self.quarter()}, TODAY)
        q = m["quarters"]["2026-Q3"]
        self.assertEqual((q["book_to_bill"], q["yen_m_per_unit"], q["export_share"]), (1.2, 5.0, 82.0))

    def test_checks(self):
        quarters = {f"2025-Q{i}": self.quarter() for i in range(1, 5)} | {f"2026-Q{i}": self.quarter() for i in range(1, 4)}
        self.assertEqual(jara.find_problems(jara.build_metadata(quarters, TODAY), None), [])
        quarters["2026-Q3"]["shipments_units"] = 70_000
        self.assertTrue(jara.find_problems(jara.build_metadata(quarters, TODAY), None))


class Trade(unittest.TestCase):
    NAMES = {392: {"iso": "JPN", "name": "Japan"}, 276: {"iso": "DEU", "name": "Germany"}}

    def test_world_rows_only(self):
        rows = [
            {"reporterCode": 392, "partnerCode": 0, "cmdCode": "847950", "primaryValue": 1.2e9, "qty": 100_000, "qtyUnitCode": 5},
            {"reporterCode": 392, "partnerCode": 156, "cmdCode": "847950", "primaryValue": 5e8},
            {"reporterCode": 276, "partnerCode": 0, "cmdCode": "847950", "primaryValue": 6e8, "qty": 9, "qtyUnitCode": 8},
        ]
        self.assertEqual(ct.by_country(rows, self.NAMES),
                         {"JPN": {"value": 1_200_000_000, "units": 100_000}, "DEU": {"value": 600_000_000, "units": None}})

    def test_latest_year_complete_only_once_big_exporters_report(self):
        years = {
            "2023": {"exports": {"JPN": {"value": 100}, "DEU": {"value": 50}, "X": {"value": 2}}},
            "2024": {"exports": {"JPN": {"value": 110}, "DEU": {"value": 55}}},
            "2025": {"exports": {"DEU": {"value": 60}}},
        }
        self.assertEqual(ct.complete_years(years), ["2023", "2024"])


if __name__ == "__main__":
    unittest.main()
