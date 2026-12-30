import unittest
from datetime import date

from app.ingestion import epoch_chip_sales as ecs

TODAY = date(2026, 12, 30)
HEADER = "Start date,Chip manufacturer,Compute estimate in H100e (median),Incomplete,Total TDP (W)\n"


def quarter(start="2026-04-01", total=500_000.0, partial=False):
    q = {"start": start, "name": ecs.quarter_name(start), "makers": {"NVIDIA": total}, "total": total}
    return {**q, "partial": True} if partial else q


class BuildMetadata(unittest.TestCase):
    def test_sums_makers_and_marks_partial(self):
        text = HEADER + (
            "2026-01-01,Nvidia,100000,,70000000\n"
            "2026-01-01,Nvidia,50000,,35000000\n"
            "2026-01-01,AMD,20000,,\n"
            "2026-04-01,Nvidia,200000,,140000000\n"  # AMD not in yet
            "2026-07-01,Nvidia,10000,True,7000000\n"
            "2026-07-01,AMD,5000,,3000000\n"
        )
        q1, q2, q3 = ecs.build_metadata(text, TODAY)["quarters"]
        self.assertEqual((q1["name"], q1["makers"], q1["total"]), ("Q1 2026", {"NVIDIA": 150000.0, "AMD": 20000.0}, 170000.0))
        self.assertEqual(q1["power"], {"NVIDIA": 105.0})
        self.assertNotIn("partial", q1)
        self.assertTrue(q2["partial"])
        self.assertTrue(q3["partial"])

    def test_quarter_name(self):
        self.assertEqual([ecs.quarter_name(f"2025-{m}-01") for m in ("01", "04", "07", "10")], ["Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025"])


class FindProblems(unittest.TestCase):
    def test_checks(self):
        starts = [f"{y}-{m}-01" for y in (2023, 2024, 2025, 2026) for m in ("01", "04", "07", "10")]
        good = [quarter(s) for s in starts]
        self.assertEqual(ecs.find_problems({"quarters": good}, TODAY), [])
        for bad, expected in (
            (good[:5], "only 5"),
            (good[:-1] + [quarter("2026-11-01")], "not the start"),
            (good[:-1] + [quarter(total=1e9)], "out of range"),
            (good[:-1] + [{**quarter(), "power": {"NVIDIA": 1e6}}], "MW is out of range"),
            (good[:-1] + [quarter(total=10.0)], "only 10 H100e"),
            ([quarter(s) for s in starts[:12]] + [quarter(s, partial=True) for s in starts[12:]], "newest complete"),
        ):
            self.assertIn(expected, " ".join(ecs.find_problems({"quarters": bad}, TODAY)))


if __name__ == "__main__":
    unittest.main()
