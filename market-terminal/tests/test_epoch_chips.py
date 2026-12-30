import unittest
from datetime import date

from app.ingestion import epoch, epoch_chips as ec

TODAY = date(2026, 12, 30)


def chip(**changes):
    base = {"name": "A", "org": "X", "date": "2026-01-01", "performance": 1e15, "power": 700.0, "memory": 8e10}
    return {k: v for k, v in {**base, **changes}.items() if v is not None}


class MergeVariants(unittest.TestCase):
    def test_same_specs_keep_the_earliest(self):
        merged = ec.merge_variants([chip(name="B", date="2026-02-01"), chip()])
        self.assertEqual([(c["name"], c["date"]) for c in merged], [("A", "2026-01-01")])

    def test_more_memory_is_a_different_chip(self):
        self.assertEqual(len(ec.merge_variants([chip(), chip(name="B", memory=1.4e11)])), 2)

    def test_missing_memory_joins_the_earliest_match(self):
        merged = ec.merge_variants(
            [chip(), chip(name="B", memory=1.4e11, date="2027-01-01"), chip(name="C", memory=None, date="2025-06-01")]
        )
        self.assertEqual([(c["name"], c["date"]) for c in merged], [("A", "2025-06-01"), ("B", "2027-01-01")])


class PowerEstimated(unittest.TestCase):
    def test_notes(self):
        for note, expected in {
            "Google does not officially state TPUv6's TDP. In the blog": True,
            "No official TDP, SemiAnalysis estimates 300W": True,
            "Source for TDP: https://newsletter.semianalysis.com/p/x": True,
            "Listed performance figures are without sparsity.": False,
            "": False,
        }.items():
            self.assertEqual(bool(ec.POWER_ESTIMATED.search(note)), expected, note)


class FindProblems(unittest.TestCase):
    def test_checks(self):
        good = [chip() for _ in range(40)]
        self.assertEqual(ec.find_problems({"chips": good}, TODAY), [])
        for bad, expected in (
            (good[:5], "only 5"),
            (good[1:] + [chip(performance=1e18)], "out of range"),
            (good[1:] + [chip(power=20.0)], "implausible"),
            ([chip(date="2020-01-01") for _ in range(40)], "newest"),
        ):
            self.assertIn(expected, " ".join(ec.find_problems({"chips": bad}, TODAY)))


class Shrinkage(unittest.TestCase):
    def test_limit(self):
        self.assertEqual(epoch.shrinkage(100, 95), [])
        self.assertTrue(epoch.shrinkage(100, 80))


if __name__ == "__main__":
    unittest.main()
