import unittest
from datetime import date

from app.ingestion import bank_incidents as bi

TODAY = date(2026, 12, 31)
CSV = (
    "\ufeffRecord,Made public,Institution,Country,Type\n"
    "A-1,2026-01-05,Bank A,UA,Services down\n"
    "A-2,2026-03-10,Bank B,NL,Data breach; Services down\n"
    "A-3,2026-12-30,Bank C,US,Data breach\n"
    "A-4,,Bank D,US,Money stolen\n"
)


class BankIncidents(unittest.TestCase):
    def test_counts_by_month_with_empty_months(self):
        m = bi.build_metadata(bi.parse(CSV.lstrip("\ufeff")), TODAY)
        self.assertEqual(m["months"]["2026-01"], 1)
        self.assertEqual(m["months"]["2026-02"], 0)
        self.assertEqual(len(m["months"]), 12)
        self.assertEqual(m["types"]["2026-03"], {"Data breach": 1, "Services down": 1, "Money stolen": 0})
        self.assertEqual((m["total"], m["undated"], m["countries"]), (3, 1, 3))

    def test_missing_date_column_fails(self):
        with self.assertRaises(ValueError):
            bi.parse("Record,Date\nA-1,2026-01-01\n")

    def test_checks(self):
        m = bi.build_metadata(bi.parse(CSV), TODAY)
        problems = bi.find_problems(m, {"total": 520}, TODAY)
        self.assertTrue(any("only" in p for p in problems))
        self.assertTrue(any("fell" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
