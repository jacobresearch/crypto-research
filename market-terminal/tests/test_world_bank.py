import unittest
from datetime import date

from app.ingestion import world_bank as wb

TODAY = date(2026, 12, 30)


def good_data():
    years = range(1960, 2026)
    dependency = {c: {y: 10 + (y - 1960) * 0.2 for y in years} for c in wb.COUNTRIES}
    working_age = {c: {y: 1_000_000.0 for y in years} for c in wb.COUNTRIES}
    return dependency, working_age


class FindProblems(unittest.TestCase):
    def check(self, change, expected):
        dependency, working_age = good_data()
        change(dependency, working_age)
        problems = " | ".join(wb.find_problems(dependency, working_age, TODAY))
        self.assertIn(expected, problems)

    def test_good_data_passes(self):
        self.assertEqual(wb.find_problems(*good_data(), TODAY), [])

    def test_missing_country(self):
        self.check(lambda d, w: d.pop("JPN"), "JPN: only 0 years")

    def test_gap(self):
        self.check(lambda d, w: d["USA"].pop(1990), "USA: missing years")

    def test_jump(self):
        self.check(lambda d, w: d["CHN"].update({2025: 60}), "CHN 2025: jumped")

    def test_missing_population(self):
        self.check(lambda d, w: w["IND"].pop(2025), "IND 2025: no working-age")

    def test_different_latest_years(self):
        self.check(lambda d, w: d["KOR"].pop(2025), "different years")

    def test_stale(self):
        self.assertTrue(wb.find_problems(*good_data(), date(2030, 1, 1)))


class ReviewReasons(unittest.TestCase):
    old = {"s": ("2025-07-01", 20.0)}

    def test_no_change(self):
        self.assertEqual(wb.review_reasons(self.old, {"s": ("2025-07-01", 20.1)}), [])

    def test_new_year_and_revision(self):
        self.assertIn("new data", wb.review_reasons(self.old, {"s": ("2026-07-01", 20.1)})[0])
        self.assertIn("revised", wb.review_reasons(self.old, {"s": ("2025-07-01", 21.0)})[0])

    def test_going_backwards_fails(self):
        with self.assertRaises(ValueError):
            wb.review_reasons(self.old, {"s": ("2024-07-01", 20.0)})


class ParseResponse(unittest.TestCase):
    def test_error_payload(self):
        with self.assertRaises(ValueError):
            wb.parse_response([{"message": [{"id": "120"}]}])


if __name__ == "__main__":
    unittest.main()
