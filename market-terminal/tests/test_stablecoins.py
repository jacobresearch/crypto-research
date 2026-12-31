import unittest
from datetime import date, datetime, timezone

from app.ingestion import stablecoins as sc

TODAY = date(2026, 12, 31)


def ts(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


COINS = [
    {"id": 2, "name": "USD Coin", "symbol": "USDC", "pegType": "peggedUSD", "pegMechanism": "fiat-backed",
     "circulating": {"peggedUSD": 60e9}, "circulatingPrevMonth": {"peggedUSD": 50e9}, "chains": ["Ethereum", "Solana"]},
    {"id": 1, "name": "Tether", "symbol": "USDT", "pegType": "peggedUSD", "pegMechanism": "fiat-backed",
     "circulating": {"peggedUSD": 150e9}, "circulatingPrevMonth": {}, "chains": ["Tron"]},
    {"id": 50, "name": "Euro Coin", "symbol": "EURC", "pegType": "peggedEUR", "pegMechanism": "fiat-backed",
     "price": 1.1, "circulating": {"peggedEUR": 1e9}, "chains": []},
    {"id": 5, "name": "Dai", "symbol": "DAI", "pegType": "peggedUSD", "pegMechanism": "crypto-backed",
     "circulating": {"peggedUSD": 4e9}, "chains": []},
    {"id": 9, "name": "Dead", "symbol": "X", "pegType": "peggedUSD", "circulating": {}},
]


class Stablecoins(unittest.TestCase):
    def test_issuers_backing_and_total(self):
        rows, backing, total = sc.build_issuers(COINS)
        self.assertEqual([r["symbol"] for r in rows], ["USDT", "USDC", "DAI", "EURC"])
        self.assertEqual(rows[1]["change_30d_pct"], 20.0)
        self.assertIsNone(rows[0]["change_30d_pct"])
        self.assertEqual(rows[3]["supply_usd_bn"], 1.1)
        self.assertEqual(total, 215.1)
        self.assertEqual(backing, [["Fiat-backed", 211.1], ["Crypto-backed", 4.0]])

    def test_chains_sorted_and_empty_dropped(self):
        chains = [{"name": "Tron", "totalCirculatingUSD": {"peggedUSD": 90e9}},
                  {"name": "Ethereum", "totalCirculatingUSD": {"peggedUSD": 130e9, "peggedEUR": 1e9}},
                  {"name": "Empty", "totalCirculatingUSD": {}}]
        self.assertEqual(sc.build_chains(chains), [["Ethereum", 131.0], ["Tron", 90.0]])

    def test_month_ends_leave_out_current_month(self):
        points = [{"date": ts(2026, 10, 15), "totalCirculatingUSD": {"peggedUSD": 1e9}},
                  {"date": ts(2026, 10, 31), "totalCirculatingUSD": {"peggedUSD": 2e9}},
                  {"date": ts(2026, 11, 30), "totalCirculatingUSD": {"peggedUSD": 3e9}},
                  {"date": ts(2026, 12, 30), "totalCirculatingUSD": {"peggedUSD": 9e9}}]
        self.assertEqual(sc.month_ends(points, TODAY), {"2026-10": 2.0, "2026-11": 3.0})

    def test_checks(self):
        m = {"total_usd_bn": 50, "issuers": [{"symbol": "USDC"}], "chains": [], "issuer_history": {"USDC": {}}}
        problems = sc.find_problems(m, {"total_usd_bn": 280})
        for expected in ("total is only", "issuers", "chains", "Tether", "history", "fell"):
            self.assertTrue(any(expected in p for p in problems), expected)


if __name__ == "__main__":
    unittest.main()
