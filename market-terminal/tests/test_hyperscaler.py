import unittest
from datetime import date
from decimal import Decimal as D

from app.signals.hyperscaler import reconstruct_discrete_series as reconstruct

FILED = date(2021, 2, 1)


def row(start, end, value):
    return (start, end, "10-Q", FILED, D(value))


class Reconstruct(unittest.TestCase):
    def test_quarters_from_year_to_date_figures(self):
        rows = [
            row(date(2020, 1, 1), date(2020, 3, 31), 41),
            row(date(2020, 1, 1), date(2020, 6, 30), 79),
            row(date(2020, 1, 1), date(2020, 9, 30), 125),
            row(date(2020, 1, 1), date(2020, 12, 31), 182),
        ]
        self.assertEqual(
            reconstruct(rows),
            {date(2020, 3, 31): D(41), date(2020, 6, 30): D(38), date(2020, 9, 30): D(46), date(2020, 12, 31): D(57)},
        )

    def test_missing_nine_months_derives_no_fourth_quarter(self):
        # Alphabet's 2019 and 2020 revenue under its current tag lacks the
        # nine-month figure; full year minus six months is not a quarter.
        rows = [
            row(date(2020, 1, 1), date(2020, 3, 31), 41),
            row(date(2020, 1, 1), date(2020, 6, 30), 79),
            row(date(2020, 1, 1), date(2020, 12, 31), 182),
        ]
        self.assertNotIn(date(2020, 12, 31), reconstruct(rows))

    def test_full_year_alone_is_not_a_quarter(self):
        rows = [row(date(2023, 1, 1), date(2023, 12, 31), 307)]
        self.assertEqual(reconstruct(rows), {})

    def test_direct_quarter_beats_derived(self):
        rows = [
            row(date(2020, 1, 1), date(2020, 3, 31), 41),
            row(date(2020, 1, 1), date(2020, 6, 30), 79),
            row(date(2020, 4, 1), date(2020, 6, 30), 39),
        ]
        self.assertEqual(reconstruct(rows)[date(2020, 6, 30)], D(39))


if __name__ == "__main__":
    unittest.main()
