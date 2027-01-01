import unittest
from datetime import date

from app.signals import free_cash_flow as fcf


class FreeCashFlow(unittest.TestCase):
    def test_calendar_quarters_and_totals(self):
        self.assertEqual(fcf.by_calendar_quarter({date(2026, 9, 30): 1, date(2025, 3, 31): 2, date(2018, 12, 31): 3}),
                         {"2026-09-30": 1, "2025-03-31": 2})
        ocf = {t: {"2026-09-30": 50e9, "2026-06-30": 40e9} for t in fcf.COMPANIES}
        capex = {t: {"2026-09-30": 60e9} for t in fcf.COMPANIES}
        ocf["ORCL"]["2026-09-30"] = 500e9  # out of range: dropped
        m = fcf.build_metadata(ocf, capex, date(2027, 1, 1))
        self.assertEqual(m["companies"]["MSFT"]["quarters"], {"2026-09-30": {"ocf": 50.0, "capex": 60.0, "fcf": -10.0}})
        self.assertEqual(m["companies"]["ORCL"]["quarters"], {})
        self.assertEqual(m["total"], {})
        self.assertIsNone(m["latest_quarter"])


if __name__ == "__main__":
    unittest.main()
