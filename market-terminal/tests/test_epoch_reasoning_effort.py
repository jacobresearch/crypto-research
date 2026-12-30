import unittest
from datetime import date

from app.ingestion import epoch_reasoning_effort as ere

TODAY = date(2026, 12, 30)
HEADER = "Model version,mean_score,Release date,Organization\n"
AIME = HEADER + (
    "big_none,0.4,2026-03-01,Lab A\n"
    "big_low,0.7,2026-03-01,Lab A\n"
    "big_high,0.9,2026-03-01,Lab A\n"
    "big_xhigh,0.92,2026-03-01,Lab A\n"  # beats high for the top band
    "big_16K,0.5,2026-03-01,Lab A\n"  # a token budget, not a setting
    "small_low,0.3,2026-05-01,Lab B\n"
    "small_high,0.5,2026-05-01,Lab B\n"  # only two bands
    "plain,0.8,2026-05-01,Lab C\n"
)
GPQA = HEADER + "big_minimal,0.6,2026-03-01,Lab A\nbig_medium,0.7,2026-03-01,Lab A\nbig_max,0.8,2026-03-01,Lab A\n"
NAMES = "model_version,display_name,model_group\nbig_none,,Big\n"


def model(name="A", day="2026-06-01", benchmarks=("aime", "gpqa"), score=0.5):
    found = {"off": ["none", score], "low": ["low", score], "highest": ["high", score]}
    return {"name": name, "org": "X", "date": day, "scores": {b: found for b in benchmarks}}


class BuildMetadata(unittest.TestCase):
    def test_bands(self):
        (big,) = ere.build_metadata(AIME, GPQA, NAMES, TODAY)["models"]
        self.assertEqual(big["name"], "Big")
        self.assertEqual(big["best"], 0.92)
        self.assertEqual(
            big["scores"]["aime"],
            {"off": ["none", 0.4], "low": ["low", 0.7], "highest": ["xhigh", 0.92]},
        )
        self.assertEqual(
            big["scores"]["gpqa"],
            {"off": ["minimal", 0.6], "medium": ["medium", 0.7], "highest": ["max", 0.8]},
        )


class FindProblems(unittest.TestCase):
    def test_checks(self):
        good = [model(str(i)) for i in range(10)]
        self.assertEqual(ere.find_problems({"models": good}, TODAY), [])
        for bad, expected in (
            ([model(str(i), benchmarks=("aime",)) for i in range(10)], "on gpqa"),
            (good[1:] + [model(score=85.0)], "not a fraction"),
            ([model(str(i), day="2025-06-01") for i in range(10)], "newest"),
        ):
            self.assertIn(expected, " ".join(ere.find_problems({"models": bad}, TODAY)))


if __name__ == "__main__":
    unittest.main()
