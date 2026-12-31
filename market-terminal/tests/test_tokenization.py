import unittest
from datetime import date, datetime, timezone

from app.ingestion import tokenization as tk

TODAY = date(2026, 12, 31)


def ms(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp() * 1000)


CATEGORIES = [
    {"id": "tokenized-products", "market_cap": 50e9},
    {"id": "tokenized-private-credit", "market_cap": 30e9},
    {"id": "tokenized-treasuries", "market_cap": 9e9},
    {"id": "tokenized-commodities", "market_cap": 5.1e9},
    {"id": "tokenized-gold", "market_cap": 4.9e9},
    {"id": "dexes", "market_cap": 99e9},
]
TOKENS = [
    {"id": "b", "name": "Bond fund", "symbol": "bf", "market_cap": 2e9},
    {"id": "a", "name": "Credit token", "symbol": "ct", "market_cap": 29e9},
    {"id": "z", "name": "Dead", "symbol": "z", "market_cap": None},
    {"id": "t", "name": "Tiny", "symbol": "t", "market_cap": 5e5},
]


class Tokenization(unittest.TestCase):
    def test_snapshot(self):
        m = tk.build_snapshot(CATEGORIES, TOKENS, TODAY)
        self.assertEqual((m["total_usd_bn"], m["token_count"]), (50.0, 2))
        self.assertEqual(m["classes"][0], ["Private credit", 30.0])
        self.assertIn(["Other commodities", 0.2], m["classes"])
        self.assertEqual([t["symbol"] for t in m["tokens"]], ["CT", "BF"])

    def test_missing_total_category_fails(self):
        with self.assertRaises(ValueError):
            tk.build_snapshot(CATEGORIES[1:], TOKENS, TODAY)

    def test_history_uses_common_complete_months(self):
        a = tk.month_ends([[ms(2026, 10, 1), 1e9], [ms(2026, 10, 31), 2e9], [ms(2026, 11, 30), 3e9], [ms(2026, 12, 30), 9e9]])
        b = tk.month_ends([[ms(2026, 11, 15), 1e9], [ms(2026, 12, 30), 1e9]])
        self.assertEqual(tk.build_history([a, b], TODAY), {"2026-11": 4.0})

    def test_checks(self):
        m = tk.build_snapshot(CATEGORIES, TOKENS, TODAY)
        m["history"] = {}
        problems = tk.find_problems(m, {"total_usd_bn": 100})
        self.assertTrue(any("tokens" in p for p in problems))
        self.assertTrue(any("history" in p for p in problems))
        self.assertTrue(any("fell" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
