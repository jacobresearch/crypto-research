import unittest
from datetime import date

from app.signals import capex_guidance as cg


def fact(start, end, val, fp="FY", form="10-K"):
    return {"start": start, "end": end, "val": val, "fp": fp, "form": form}


FACTS = {"facts": {"us-gaap": {
    "PaymentsToAcquirePropertyPlantAndEquipment": {"units": {"USD": [
        fact("2025-01-01", "2025-12-31", 70e9),
        fact("2025-10-01", "2026-09-30", 99e9, fp="Q3", form="10-Q"),  # trailing twelve months, not a year
    ]}},
    "FinanceLeasePrincipalPayments": {"units": {"USD": [fact("2025-01-01", "2025-12-31", 2.5e9)]}},
}}}


class CapexGuidance(unittest.TestCase):
    def test_actuals_use_annual_reports_only(self):
        self.assertEqual(cg.actual_capex(FACTS, False), {2025: 70.0})
        self.assertEqual(cg.actual_capex(FACTS, True), {2025: 72.5})

    def test_guided_year(self):
        self.assertEqual(cg.guided_year("full year 2025"), 2025)
        self.assertEqual(cg.guided_year("full-year fiscal 2027"), 2027)
        self.assertIsNone(cg.guided_year("Q4 2026"))
        self.assertIsNone(cg.guided_year("2025 to 2027"))

    def test_build_tracks_revisions_and_verdict(self):
        rows = [
            ({"ticker": "META", "metric": "Capital expenditures, including principal payments on finance leases", "period": "2025",
              "low": 60, "high": 65}, "q1", "u1", date(2025, 1, 29)),
            ({"ticker": "META", "metric": "Capital expenditures, including principal payments on finance leases", "period": "2025",
              "low": 70, "high": 72}, "q2", "u2", date(2025, 10, 29)),
            ({"ticker": "ORCL", "metric": "Net cash outlay for capital expenditures", "period": "fiscal 2027",
              "low": 70, "high": 70}, "q3", "u3", date(2026, 12, 14)),
        ]
        actuals = {"META": {"plain": {2025: 69.7}, "with_leases": {2025: 72.2}}}
        companies = cg.build(rows, actuals)
        meta = companies["META"]["years"]["2025"]
        self.assertEqual((meta["first_mid"], meta["last_mid"], meta["actual"], meta["vs_last_guidance"]), (62.5, 71.0, 72.2, "above"))
        self.assertEqual(companies["ORCL"]["years"], {})  # net-of-partners figure left out


if __name__ == "__main__":
    unittest.main()
