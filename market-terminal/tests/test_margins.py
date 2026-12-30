import unittest
from datetime import date
from decimal import Decimal as D

from app.signals import margins as m

Q1, Q2, Q3 = date(2026, 3, 31), date(2026, 6, 30), date(2026, 9, 30)


class GrossProfit(unittest.TestCase):
    def test_reported_wins_else_revenue_minus_cost(self):
        gross = {Q2: D(70)}
        revenue = {Q1: D(100), Q2: D(100), Q3: D(120)}
        cost = {Q1: D(40), Q2: D(35), Q3: D(60)}
        self.assertEqual(m.gross_profit_series(gross, revenue, cost), {Q1: D(60), Q2: D(70), Q3: D(60)})


class RatioSeries(unittest.TestCase):
    def test_matching_quarters_within_limits(self):
        out = m.ratio_series({Q1: D(30), Q2: D(500), Q3: D(10)}, {Q1: D(100), Q2: D(100), Q3: D(0)}, (0, 200))
        self.assertEqual(list(out), [Q1])  # Q2 is 500%, Q3 divides by zero
        self.assertAlmostEqual(out[Q1][0], 30.0)
        self.assertEqual(out[Q1][1:], (D(30), D(100)))

    def test_negative_margins_allowed(self):
        out = m.ratio_series({Q1: D(-25)}, {Q1: D(100)}, m.MARGIN_RANGE)
        self.assertAlmostEqual(out[Q1][0], -25.0)


class CheckGrossProfit(unittest.TestCase):
    def test_agreement_and_disagreement(self):
        revenue, cost = {Q1: D(100), Q2: D(100)}, {Q1: D(30), Q2: D(30)}
        self.assertEqual(m.check_gross_profit({Q1: D(70), Q2: D(70)}, revenue, cost), [])
        self.assertIn(str(Q2), m.check_gross_profit({Q1: D(70), Q2: D(60)}, revenue, cost)[0])

    def test_nothing_to_compare_is_a_problem(self):
        self.assertTrue(m.check_gross_profit({}, {Q1: D(100)}, {Q1: D(30)}))


if __name__ == "__main__":
    unittest.main()
