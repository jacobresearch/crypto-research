import unittest
from datetime import date

from app.ingestion import epoch_data_centers as edc

TODAY = date(2026, 12, 30)


def timeline(*points, name="A"):
    return [{"Data center": name, "Date": d, "IT power (MW)": str(mw)} for d, mw in points]


def centre(**changes):
    base = {"name": "A", "org": "Meta", "group": "Meta", "power": 100.0, "points": [["2026-10-01", 100.0]]}
    return {**base, **changes}


class BuildPoints(unittest.TestCase):
    def test_keeps_only_changes_from_first_power(self):
        rows = timeline(("2026-03-01", 100.0), ("2025-01-01", 0.0), ("2026-01-01", 0.0), ("2026-06-01", 100.0), ("2027-02-01", 250.0))
        self.assertEqual(edc.build_points(rows), [["2026-03-01", 100.0], ["2027-02-01", 250.0]])

    def test_same_date_takes_the_later_row(self):
        rows = timeline(("2026-03-01", 100.0), ("2026-03-01", 150.0))
        self.assertEqual(edc.build_points(rows), [["2026-03-01", 150.0]])

    def test_power_on(self):
        points = [["2026-03-01", 100.0], ["2027-02-01", 250.0]]
        self.assertEqual(edc.power_on(points, "2026-02-28"), 0.0)
        self.assertEqual(edc.power_on(points, TODAY.isoformat()), 100.0)


class BuildMetadata(unittest.TestCase):
    def test_owner_groups_and_today(self):
        timelines = (
            "Data center,Date,IT power (MW),Power (MW)\n"
            "Colossus,2026-01-01,300,390\nColossus,2027-06-01,900,1170\nSmall,2026-05-01,20,\nEmpty,2026-05-01,0,0\n"
        )
        centres = (
            "Name,Owner,Users,Country\n"
            'Colossus,SpaceXSI #confident,"Anthropic #confident, SpaceXSI #likely",United States\n'
            "Small,,,Malaysia\n"
            "Empty,Meta #confident,,United States\n"
        )
        metadata = edc.build_metadata(timelines, centres, TODAY)
        self.assertEqual(metadata["as_of"], "2026-12-30")
        big, small = metadata["centres"]
        self.assertEqual((big["org"], big["group"], big["power"], big["facility"]), ("xAI (SpaceX)", "xAI", 300.0, 390.0))
        self.assertEqual(small["facility"], 0.0)
        self.assertEqual(big["users"], ["Anthropic", "xAI (SpaceX)"])
        self.assertEqual((small["org"], small["group"], small["country"]), ("Unknown", "Other", "Malaysia"))
        self.assertNotIn("users", small)


class FindProblems(unittest.TestCase):
    def test_checks(self):
        good = [centre(name=str(i)) for i in range(70)]
        self.assertEqual(edc.find_problems({"centres": good}, TODAY), [])
        for bad, expected in (
            (good[:5], "only 5"),
            (good[1:] + [centre(points=[["2026-10-01", 50_000.0]])], "out of range"),
            (good[1:] + [centre(points=[["01/10/2026", 10.0]])], "bad date"),
            ([centre(name=str(i), power=1.0) for i in range(70)], "operational today"),
            ([centre(name=str(i), points=[["2025-01-01", 100.0]]) for i in range(70)], "newest"),
        ):
            self.assertIn(expected, " ".join(edc.find_problems({"centres": bad}, TODAY)))


if __name__ == "__main__":
    unittest.main()
