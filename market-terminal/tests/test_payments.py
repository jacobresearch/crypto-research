import unittest
from datetime import date

from app.ingestion import payments as p

COMPANY = {"ticker": "T", "keywords": [r"Square GPV", r"total processing volume"]}


class Extract(unittest.TestCase):
    def test_growth_next_to_amount_not_table_column(self):
        text = ("CC GPV YoY Growth 26% 22% 21% % of Total Square GPV 17% 17% 18% 19% 18% "
                "Square GPV in the first quarter was $54.1 billion, up 7.2% and 8.2% year over year.")
        found = p.extract(COMPANY, text)
        self.assertEqual((found["volume_usd_bn"], found["stated_growth_pct"], found["decimals"]), (54.1, 7.2, 1))

    def test_annual_figure_skipped(self):
        text = ("$62 billion in fourth quarter total processing volume, up 33 percent, and $119 million revenue. "
                "The Company's annual total processing volume was up 34 percent year-over-year to $222 billion.")
        self.assertIsNone(p.extract(COMPANY, text))

    def test_amount_before_growth_and_trillions(self):
        found = p.extract({"keywords": [r"Send volume"]}, "Send volume increased to $1.2 trillion, from $1.0 trillion, up 20%.")
        self.assertEqual((found["volume_usd_bn"], found["stated_growth_pct"]), (1200.0, 20.0))
        found = p.extract({"keywords": [r"\bGMV\b"]}, "Gross Merchandise Volume (“GMV”) $7.2B +31% Revenue $659M +48%")
        self.assertEqual((found["volume_usd_bn"], found["stated_growth_pct"]), (7.2, 31.0))

    def test_table_company(self):
        company = {"table": r"Volume \(\$bn\)((?:\s*\$\s*\d+(?:\.\d+)?){2,8})\s*(\d+(?:\.\d+)?)%"}
        found = p.extract(company, "Operational Metrics Volume ($bn) $22.3 $24.8 $22.8 $23.7 $25.3 13% ARPU")
        self.assertEqual((found["volume_usd_bn"], found["stated_growth_pct"]), (25.3, 13.0))


class Quarters(unittest.TestCase):
    def test_quarter_before_filing(self):
        self.assertEqual(p.quarter_before(date(2026, 11, 3)), "2026-Q3")
        self.assertEqual(p.quarter_before(date(2026, 2, 3)), "2025-Q4")
        self.assertEqual(p.quarter_before(date(2026, 4, 15)), "2026-Q1")
        self.assertEqual(p.quarter_before(date(2026, 1, 5)), "2025-Q3")

    def test_growth_check_allows_rounding_and_excludes_pairs(self):
        q = {"2025-Q1": {"volume_usd_bn": 84.0, "decimals": 0, "stated_growth_pct": 30.0},
             "2026-Q1": {"volume_usd_bn": 112.0, "decimals": 0, "stated_growth_pct": 33.0},
             "2025-Q2": {"volume_usd_bn": 20.0, "decimals": 1, "stated_growth_pct": None},
             "2026-Q2": {"volume_usd_bn": 21.0, "decimals": 1, "stated_growth_pct": 25.0}}
        kept, excluded = p.check_quarters({"ticker": "T"}, q)
        self.assertEqual(sorted(kept), ["2025-Q1", "2026-Q1"])
        self.assertEqual([e["quarter"] for e in excluded], ["2025-Q2", "2026-Q2"])

    def test_jump_flagged_unless_seasonal(self):
        q = {"2026-Q2": {"volume_usd_bn": 8.2, "stated_growth_pct": None}, "2026-Q3": {"volume_usd_bn": 17.8, "stated_growth_pct": None}}
        self.assertEqual(len(p.check_quarters({"ticker": "T"}, q)[1]), 1)
        self.assertEqual(len(p.check_quarters({"ticker": "T", "seasonal": True}, q)[1]), 0)

    def test_revenue_takes_largest_tag_and_derives_last_fiscal_quarter(self):
        def e(start, end, val):
            return {"start": start, "end": end, "val": val}
        facts = {"facts": {"us-gaap": {
            "Revenues": {"units": {"USD": [e("2024-07-01", "2024-09-30", 1e9), e("2024-10-01", "2024-12-31", 1e9),
                                           e("2025-01-01", "2025-03-31", 1e9), e("2024-07-01", "2025-06-30", 5e9)]}},
            "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [e("2024-07-01", "2024-09-30", 3e8)]}},
        }}}
        revenue = p.quarterly_revenue(facts)
        self.assertEqual(revenue["2024-Q3"], 1.0)
        self.assertEqual(revenue["2025-Q2"], 2.0)


if __name__ == "__main__":
    unittest.main()
