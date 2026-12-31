import unittest
from datetime import date, datetime, timezone

from app.ingestion import crypto_market as cm

TODAY = date(2026, 12, 31)


def ms(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp() * 1000)


class CryptoMarket(unittest.TestCase):
    def test_exchange_volume_valued_at_each_days_price(self):
        prices = cm.btc_prices({"prices": [[ms(2026, 11, 1), 100.0], [ms(2026, 11, 2), 200.0], [ms(2026, 12, 1), 300.0]]})
        points = [[ms(2026, 11, 1), "1e7"], [ms(2026, 11, 2), "1e7"], [ms(2026, 12, 1), "1e7"], [ms(2026, 10, 9), "5"]]
        self.assertEqual(cm.exchange_months(points, prices, TODAY), {"2026-11": 3.0})

    def test_offchain_venues_left_out_of_dex_volume(self):
        protocols = [{"name": "Kalshi", "chains": ["Off Chain"]}, {"name": "Poly", "chains": ["Polygon"], "category": "Prediction Market"},
                     {"name": "Uniswap V3", "chains": ["Ethereum"], "category": "Dexs"}]
        off = cm.offchain_venues(protocols)
        self.assertEqual(off, {"Kalshi", "Poly"})
        day = int(datetime(2026, 11, 3, tzinfo=timezone.utc).timestamp())
        breakdown = [[day, {"Kalshi": 5e9, "Uniswap V3": 2e9, "Poly": 1e9}], [day + 86400, {"Uniswap V3": 1e9, "Dead": None}]]
        self.assertEqual(cm.dex_history(breakdown, off, TODAY), {"2026-11": 3.0})

    def test_dex_venues_combine_versions(self):
        protocols = [
            {"name": "Uniswap V3", "parentProtocol": "parent#uniswap", "total30d": 24e9, "chains": ["Ethereum", "Base"]},
            {"name": "Uniswap V4", "parentProtocol": "parent#uniswap", "total30d": 23e9, "chains": ["Ethereum", "Unichain"]},
            {"name": "Orca DEX", "total30d": 6e9, "chains": ["Solana"]},
            {"name": "Kalshi", "total30d": 20e9, "chains": ["Off Chain"]},
        ]
        rows = cm.dex_venues(protocols, {"Kalshi"})
        self.assertEqual(rows[0], {"name": "Uniswap", "volume_30d_usd_bn": 47.0, "chain_count": 3})
        self.assertEqual([r["name"] for r in rows], ["Uniswap", "Orca DEX"])

    def test_checks(self):
        m = {"global": {"market_cap_usd_bn": 100}, "exchanges": [], "dex_monthly_usd_bn": {},
             "treasuries": {"bitcoin": {"companies": []}}}
        problems = cm.find_problems(m, {"global": {"market_cap_usd_bn": 3000}})
        for expected in ("market value is only", "exchanges", "DEX", "company", "fell"):
            self.assertTrue(any(expected in p for p in problems), expected)


if __name__ == "__main__":
    unittest.main()
