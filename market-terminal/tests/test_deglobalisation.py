import calendar
import unittest
from datetime import date

from app.ingestion import fx_reserves as fx
from app.ingestion import manufacturing_construction as mfg
from app.ingestion import stablecoin_supply as sc
from app.ingestion import world_trade as wt

TODAY = date(2026, 12, 30)


def wb_row(country, year, indicator, value):
    return {"countryiso3code": country, "date": str(year), "indicator": {"id": indicator}, "value": value}


class WorldTrade(unittest.TestCase):
    def payload(self, latest_world=58.0):
        rows = []
        for country in wt.COUNTRIES:
            for year in range(1970, 2026):
                trade = latest_world if (country == "WLD" and year == 2025) else 50.0
                rows += [wb_row(country, year, wt.INDICATOR, trade),
                         wb_row(country, year, "NE.EXP.GNFS.ZS", 25.5),
                         wb_row(country, year, "NE.IMP.GNFS.ZS", 24.5)]
        return [{"pages": 1, "lastupdated": "2026-12-16"}, rows]

    def test_year_that_disagrees_with_its_parts_is_left_out(self):
        series, dropped, _ = wt.parse(self.payload(latest_world=69.7))
        self.assertNotIn("2025", series["WLD"])
        self.assertEqual(dropped, {"WLD": ["2025"]})
        self.assertIn("2025", series["USA"])

    def test_checks(self):
        m = wt.build_metadata(*wt.parse(self.payload(latest_world=52.0)), TODAY)
        self.assertEqual(wt.find_problems(m, None, TODAY), [])
        m["series"]["WLD"]["2025"] = 65.0
        self.assertTrue(wt.find_problems(m, None, TODAY))


class Reserves(unittest.TestCase):
    def rows(self, quarter, usd):
        shares = {"CI_USD": usd, "CI_EUR": 20.0, "CI_JPY": 5.0, "CI_AUD": 3.0, "CI_OTHC": 72.0 - usd}
        return [{"TIME_PERIOD": quarter, "FXR_CURRENCY": c, "OBS_VALUE": str(v)} for c, v in shares.items()] + [
            {"TIME_PERIOD": quarter, "FXR_CURRENCY": "CI_T", "OBS_VALUE": "100"}]

    def test_other_currencies_are_grouped(self):
        shares = fx.parse_shares(self.rows("2026-Q3", 56.0))
        self.assertEqual(shares["2026-Q3"], {"US dollar": 56.0, "Euro": 20.0, "Japanese yen": 5.0, "Other": 19.0})

    def test_checks(self):
        quarters = [f"{y}-Q{q}" for y in range(1999, 2027) for q in range(1, 5)][:111]
        rows = [r for q in quarters for r in self.rows(q, 60.0)]
        m = fx.build_metadata(fx.parse_shares(rows), {}, TODAY)
        self.assertEqual(m["latest"], "2026-Q3")
        self.assertEqual(fx.find_problems(m, None, TODAY), [])
        m["quarters"]["2026-Q3"]["US dollar"] = 66.0
        problems = fx.find_problems(m, None, TODAY)
        self.assertTrue(any("sum" in p for p in problems) and any("moved" in p for p in problems))


class ManufacturingConstruction(unittest.TestCase):
    def months(self, n=250):
        out, m = {}, "2006-01"
        for _ in range(n):
            out[m] = 100_000.0
            m = mfg.next_month(m)
        return out

    def test_next_month(self):
        self.assertEqual((mfg.next_month("2025-12"), mfg.next_month("2026-09")), ("2026-01", "2026-10"))

    def test_checks(self):
        months = self.months()
        m = mfg.build_metadata(months, TODAY)
        self.assertEqual(m["latest"], "2026-10")
        self.assertEqual(m["months"]["2026-10"], 100.0)
        self.assertEqual(mfg.find_problems(m, None, TODAY), [])
        del months["2020-05"]
        self.assertTrue(mfg.find_problems(mfg.build_metadata(months, TODAY), None, TODAY))


class Stablecoins(unittest.TestCase):
    def point(self, day, usd, eur=1e9, var=2e9):
        ts = calendar.timegm(date.fromisoformat(day).timetuple()) + 12 * 3600
        return {"date": str(ts), "totalCirculatingUSD": {"peggedUSD": usd, "peggedEUR": eur, "peggedVAR": var}}

    def test_month_ends_and_latest(self):
        points = [self.point(d, v) for d, v in
                  [("2025-12-30", 290e9), ("2026-11-29", 270e9), ("2026-11-30", 275e9), ("2026-12-30", 280e9)]]
        m = sc.build_metadata(points, TODAY)
        self.assertEqual(m["months"]["2026-11"], {"US dollar": 275.0, "Euro": 1.0, "Other": 2.0})
        self.assertEqual((m["latest_day"], m["latest_total"], m["year_ago_day"]), ("2026-12-30", 283.0, "2025-12-30"))
        self.assertEqual(m["top_other_pegs"][0], ["VAR", 2.0])
        self.assertEqual(sc.find_problems(m, None, TODAY), [])
        self.assertTrue(sc.find_problems(m, {"latest_total": 400.0}, TODAY))


if __name__ == "__main__":
    unittest.main()
