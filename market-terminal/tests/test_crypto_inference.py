import unittest
from datetime import date

from app.ingestion import crypto_inference as ci

TODAY = date(2027, 1, 1)


def escaped(s: str) -> str:
    """How Next.js pages embed their data: inside a string, with quotes escaped."""
    return 'self.__next_f.push([1,"' + s.replace('"', '\\"') + '"])'


class Parsers(unittest.TestCase):
    def test_surplus_and_antseed(self):
        self.assertEqual(ci.parse_surplus({"daily": [{"date": "2026-12-30", "input_tokens": 10, "output_tokens": 2}]}),
                         {"2026-12-30": 12.0})
        self.assertEqual(ci.parse_antseed({"data": {"days": [{"day": "2026-12-30", "tokens_in": 5, "tokens_out": 1}]}}),
                         {"2026-12-30": 6.0})

    def test_chutes_sums_every_chute(self):
        rows = [{"date": "2026-12-30", "total_input_tokens": 10, "total_output_tokens": 1},
                {"date": "2026-12-30", "total_input_tokens": 5, "total_output_tokens": None},
                {"date": "2026-12-29", "total_input_tokens": 1, "total_output_tokens": 1}]
        self.assertEqual(ci.parse_chutes(rows), {"2026-12-30": 16.0, "2026-12-29": 2.0})

    def test_near_daily_array(self):
        html = escaped('"weeks":["2026-12-21"],"tokens":[9],"daily":{"start":"2026-12-29","end":"2026-12-31","total":[1,2,3]}')
        self.assertEqual(ci.parse_near(html), {"2026-12-29": 1.0, "2026-12-30": 2.0, "2026-12-31": 3.0})

    def test_engy_totals(self):
        html = escaped('{"date":"2026-12-30","values":{"s1":4,"s2":6},"total":10,"open":null}')
        self.assertEqual(ci.parse_engy(html), {"2026-12-30": 10.0})

    def test_orbio_input_and_output(self):
        html = escaped('{"day":"2026-12-29","models":[{"model":"a","tokens":"7"}],"inputTokens":"100","outputTokens":"5"},'
                       '{"day":"2026-12-30","models":[],"inputTokens":"200","outputTokens":"1"}')
        self.assertEqual(ci.parse_orbio(html), {"2026-12-29": 105.0, "2026-12-30": 201.0})

    def test_openrouter_sums_models(self):
        html = escaped('{"x":"2026-12-30 00:00:00","ys":{"a/b":10,"Others":5}},{"x":"2026-12-31 00:00:00","ys":{"a/b":1}}')
        self.assertEqual(ci.parse_openrouter(html), {"2026-12-30": 15.0, "2026-12-31": 1.0})

    def test_missing_data_fails_loudly(self):
        for parse in (ci.parse_near, ci.parse_engy, ci.parse_orbio, ci.parse_openrouter):
            with self.assertRaises(ValueError):
                parse("<html></html>")


class Merge(unittest.TestCase):
    def test_keeps_stored_days_drops_today_and_replaces_with_fresh(self):
        stored = {"2026-12-01": {"Engy (SN53)": 5}, "2026-12-30": {"Surplus": 1}}
        fresh = {"Surplus": {"2026-12-30": 9, "2027-01-01": 99}, "Venice": {"2026-12-30": 3, "2026-12-29": 0}}
        days = ci.merge(stored, fresh, TODAY)
        self.assertEqual(days, {"2026-12-01": {"Engy (SN53)": 5}, "2026-12-30": {"Surplus": 9, "Venice": 3}})

    def test_checks(self):
        m = ci.build_metadata({"2026-12-31": {"Surplus": 50e9}}, ["Surplus"], {"Venice": "HTTPError"}, TODAY)
        problems = ci.find_problems(m, {"latest_total": 3e12})
        self.assertTrue(any("providers read" in p for p in problems))
        self.assertTrue(any("only 50.0B" in p for p in problems))
        self.assertTrue(any("fell" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
