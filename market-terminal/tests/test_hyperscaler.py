import unittest
from datetime import date

from app.signals.hyperscaler import AGG_COMPANIES, build_aggregate_series, compute_yoy


class Aggregate(unittest.TestCase):
    def test_complete_and_partial_periods(self):
        self.assertEqual(set(AGG_COMPANIES), {"MSFT", "GOOGL", "META", "AMZN"})
        prior, current = date(2023, 3, 31), date(2024, 3, 31)
        data = {ticker: {prior: 4, current: 5} for ticker in AGG_COMPANIES}
        data["ORCL"] = {current: 100}
        series = build_aggregate_series(data, AGG_COMPANIES)
        self.assertEqual(series, {prior: 16, current: 20})
        self.assertEqual(compute_yoy(series)[0][1], 25)
        del data["META"][current]
        self.assertEqual(build_aggregate_series(data, AGG_COMPANIES), {prior: 16})
        data["MSFT"][date(2023, 3, 30)] = 4
        self.assertEqual(build_aggregate_series(data, AGG_COMPANIES), {})
