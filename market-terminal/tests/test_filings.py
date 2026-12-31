import unittest
from datetime import date

from app import filings

RECENT = {
    "form": ["10-Q", "8-K", "8-K", "4", "10-K/A", "10-Q"],
    "items": ["", "2.02,9.01", "5.02", "", "", ""],
    "accessionNumber": ["a1", "a2", "a3", "a4", "a5", "a6"],
    "filingDate": ["2026-11-01", "2026-10-28", "2026-10-01", "2026-10-02", "2026-03-01", "2023-05-01"],
    "reportDate": ["2026-09-30", "", "", "", "2025-12-31", "2023-03-31"],
    "primaryDocument": ["q3.htm", "r.htm", "x.htm", "f4.xml", "k.htm", "old.htm"],
}


class Filings(unittest.TestCase):
    def test_wanted_keeps_reports_and_earnings_8ks_in_window(self):
        found = filings.wanted(RECENT, date(2024, 12, 1))
        self.assertEqual([(f["form"], f["period"]) for f in found],
                         [("10-Q", "2026-Q3"), ("8-K", "2026-Q3"), ("10-K/A", "2025-Q4")])
        self.assertIsNone(found[1]["primary"])

    def test_quarters(self):
        self.assertEqual(filings.quarter_of(date(2026, 9, 30)), "2026-Q3")
        self.assertEqual(filings.quarter_before(date(2026, 2, 5)), "2025-Q4")

    def test_safe_names(self):
        self.assertEqual(filings.safe_name("ex99-1 earnings (Q3).htm"), "ex99-1_earnings_Q3_.htm")


if __name__ == "__main__":
    unittest.main()
