import contextlib
import io
import unittest
from datetime import date
from unittest import mock

from app.ingestion import country_indicators as ci

TODAY = date(2026, 12, 30)
AGEING, HEALTH, PENSIONS = ci.INDICATORS


def good_data():
    years = range(1960, 2026)
    dependency = {c: {y: 10 + (y - 1960) * 0.2 for y in years} for c in ci.WORLD_BANK_COUNTRIES}
    working_age = {c: {y: 1_000_000.0 for y in years} for c in ci.WORLD_BANK_COUNTRIES}
    return dependency, working_age


class FindProblems(unittest.TestCase):
    def check(self, change, expected):
        dependency, working_age = good_data()
        change(dependency, working_age)
        problems = " | ".join(ci.find_problems(AGEING, dependency, working_age, TODAY))
        self.assertIn(expected, problems)

    def test_good_data_passes(self):
        self.assertEqual(ci.find_problems(AGEING, *good_data(), TODAY), [])

    def test_missing_country(self):
        self.check(lambda d, w: d.pop("JPN"), "JPN: only 0 years")

    def test_gap(self):
        self.check(lambda d, w: d["USA"].pop(1990), "USA: missing years")

    def test_jump(self):
        self.check(lambda d, w: d["CHN"].update({2025: 60}), "CHN 2025: jumped")

    def test_missing_population(self):
        self.check(lambda d, w: w["IND"].pop(2025), "IND 2025: no working_age")

    def test_different_latest_years(self):
        self.check(lambda d, w: d["KOR"].pop(2025), "different years")

    def test_stale(self):
        self.assertTrue(ci.find_problems(AGEING, *good_data(), date(2030, 1, 1)))


class HealthSpending(unittest.TestCase):
    def series(self):
        return {c: {y: 5 + (y - 2000) * 0.1 for y in range(2000, 2024)} for c in ci.WORLD_BANK_COUNTRIES}

    def test_countries_may_end_in_different_years(self):
        series = self.series()
        series["KOR"][2024] = 7.4
        self.assertEqual(ci.find_problems(HEALTH, series, None, TODAY), [])

    def test_out_of_range(self):
        series = self.series()
        series["USA"][2023] = 45
        self.assertIn("out of range", " ".join(ci.find_problems(HEALTH, series, None, TODAY)))

    def test_rows_have_no_companion(self):
        row = ci.build_rows(HEALTH, self.series(), None, "2026-12-16")[0]
        self.assertEqual(row[0], "government_health_spending_wld")
        self.assertEqual(set(row[3]), {"source", "source_updated", "indicator"})


class Main(unittest.TestCase):
    def test_one_failure_does_not_block_the_rest(self):
        good = [("s", "2023-07-01", 1.0, {"source_updated": "x"})]
        load = lambda ind: good if ind is HEALTH else (_ for _ in ()).throw(ValueError("bad"))
        with mock.patch.object(ci, "load", load), mock.patch.object(ci, "store", return_value=[]) as store, \
             mock.patch("sys.argv", ["country_indicators"]), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):
                ci.main()
        self.assertEqual([c.args for c in store.call_args_list], [(HEALTH, good)])


class ReviewReasons(unittest.TestCase):
    old = {"s": ("2025-07-01", 20.0)}

    def test_no_change(self):
        self.assertEqual(ci.review_reasons(self.old, {"s": ("2025-07-01", 20.1)}, 0.5), [])

    def test_new_year_and_revision(self):
        self.assertIn("new data", ci.review_reasons(self.old, {"s": ("2026-07-01", 20.1)}, 0.5)[0])
        self.assertIn("revised", ci.review_reasons(self.old, {"s": ("2025-07-01", 21.0)}, 0.5)[0])

    def test_going_backwards_fails(self):
        with self.assertRaises(ValueError):
            ci.review_reasons(self.old, {"s": ("2024-07-01", 20.0)}, 0.5)


class ParseResponse(unittest.TestCase):
    def test_error_payload(self):
        with self.assertRaises(ValueError):
            ci.parse_world_bank([{"message": [{"id": "120"}]}])

    def test_oecd(self):
        head = "\ufeffREF_AREA,TIME_PERIOD,OBS_VALUE\n"
        series, _ = ci.parse_oecd(head + "JPN,2020,9.6\nJPN,2021,\nKOR,2020,3.5\n")
        self.assertEqual(series, {"JPN": {2020: 9.6}, "KOR": {2020: 3.5}})
        for bad in ("NoRecordsFound", head + "JPN,2020,9.6\nJPN,2020,9.7\n"):
            with self.assertRaises(ValueError):
                ci.parse_oecd(bad)


if __name__ == "__main__":
    unittest.main()
