import unittest

from app import companies


class Registry(unittest.TestCase):
    def test_one_record_many_narratives(self):
        amazon = companies.by_ticker("AMZN")
        self.assertEqual(amazon["cik"], "0001018724")
        for category in ("ai", "robotics", "payments"):
            self.assertIn("AMZN", [c["ticker"] for c in companies.in_category(category)])

    def test_every_dataset_company_has_a_cik(self):
        for c in companies.load():
            if c["datasets"]:
                self.assertEqual(len(c["cik"]), 10, c["ticker"])

    def test_for_dataset_and_cik_of(self):
        self.assertIn("NVDA", [c["ticker"] for c in companies.for_dataset("sec_financials")])
        self.assertEqual(companies.cik_of("PYPL"), "0001633917")
        with self.assertRaises(KeyError):
            companies.cik_of("stripe")
        with self.assertRaises(KeyError):
            companies.by_ticker("NOPE")

    def test_ticker_checked_against_sec(self):
        entry = {"ticker": "MSFT", "cik": "0001018724"}
        self.assertIsNone(companies.check_against_sec(entry, {"tickers": ["MSFT"], "name": "Microsoft"}))
        self.assertIn("belongs to", companies.check_against_sec(entry, {"tickers": ["AMZN"], "name": "AMAZON COM INC"}))


if __name__ == "__main__":
    unittest.main()
