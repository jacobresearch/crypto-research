import unittest
from datetime import date

from app.ingestion import data_center_construction as dc

ROWS = [
    ("Value of Private Construction Put in Place",),
    (None,),
    ("Date", "Total", "Nonresidential", "Office", "General", "Data center", "Manufacturing", "General"),
    ("Oct-26p", 1665448, 800505, 154045, 45895, 105186, 200000, 1),
    ("Sep-26r", 1631808, 792870, 147041, 46356, 97392, 201000, 1),
    ("Jan-14", 1, 500000, 1, 40000, 1500, 60000, 1),
    ("Note", None, None, None, None, None, None, None),
]


class DataCenterConstruction(unittest.TestCase):
    def test_parse(self):
        months, prelim = dc.parse(ROWS)
        self.assertEqual(list(months), ["2014-01", "2026-09", "2026-10"])
        self.assertEqual(months["2026-10"], {"data_centers": 105.186, "general_office": 45.895,
                                              "manufacturing": 200.0, "nonresidential": 800.505})
        self.assertEqual(prelim, ["2026-10"])

    def test_missing_column_fails(self):
        with self.assertRaises(ValueError):
            dc.parse([("Date", "Total", "Nonresidential"), ("Oct-26", 1, 2)])

    def test_checks(self):
        months, prelim = dc.parse(ROWS)
        problems = dc.find_problems(dc.build_metadata(months, prelim, date(2027, 1, 1)), None, date(2027, 1, 1))
        self.assertTrue(any("only 3 months" in p for p in problems))
        self.assertTrue(any("moved" in p for p in problems))

    def test_old_jumps_are_not_checked(self):
        months = {f"{2014 + i // 12}-{i % 12 + 1:02d}": {"data_centers": 1.0 if i != 5 else 3.0, "nonresidential": 500.0} for i in range(120)}
        m = dc.build_metadata(months, [], date(2024, 1, 1))
        self.assertFalse(any("moved" in p for p in dc.find_problems(m, None, date(2024, 1, 1))))


if __name__ == "__main__":
    unittest.main()
