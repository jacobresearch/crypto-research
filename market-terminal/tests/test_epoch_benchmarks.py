import io
import unittest
import zipfile
from datetime import date
from unittest import mock

from app.ingestion import epoch, epoch_benchmarks as eb

TODAY = date(2026, 12, 30)

SCORES = (
    "Model version,mean_score,Release date,Organization,Training compute (FLOP)\n"
    "big-v1,0.7,2025-02-01,Lab A,3e25\n"
    "small-v2_high,0.72,2025-07-01,Lab B,6e23\n"
    "finetune,0.34,2024-12-31,Lab C,4e20\n"  # only its fine-tuning compute
    "closed,0.9,2026-01-01,Lab D,\n"
)
NAMES = (
    "model_version,display_name,model_group\n"
    "big-v1,Big (Feb 2025),Big\n"
    "small-v2_high,,Small 2\n"
)


def model(**changes):
    return {"name": "A", "org": "X", "date": "2026-06-01", "score": 0.5, "compute": 1e24, **changes}


class BuildMetadata(unittest.TestCase):
    def test_names_and_filters(self):
        metadata = eb.build_metadata(SCORES, NAMES, TODAY)
        self.assertEqual(
            [(m["name"], m["score"], m["compute"]) for m in metadata["models"]],
            [("Big (Feb 2025)", 0.7, 3e25), ("Small 2", 0.72, 6e23)],
        )


class FindProblems(unittest.TestCase):
    def test_checks(self):
        good = [model() for _ in range(60)]
        self.assertEqual(eb.find_problems({"models": good}, TODAY), [])
        for bad, expected in (
            (good[:5], "only 5"),
            (good[1:] + [model(score=72.0)], "not a fraction"),
            (good[1:] + [model(compute=1e31)], "out of range"),
            (good[1:] + [model(date="2027-02-01")], "future"),
            ([model(date="2025-01-01") for _ in range(60)], "newest"),
        ):
            self.assertIn(expected, " ".join(eb.find_problems({"models": bad}, TODAY)))


class FetchFromZip(unittest.TestCase):
    def test_reads_members_with_one_download(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("a.csv", "x\n1\n")
            archive.writestr("b.csv", "\ufeffy\n2\n")
        with mock.patch.object(epoch, "fetch_bytes", return_value=buffer.getvalue()) as fetch:
            downloads = {}
            self.assertEqual(epoch.fetch_csv("https://e/d.zip#a.csv", downloads), "x\n1\n")
            self.assertEqual(epoch.fetch_csv("https://e/d.zip#b.csv", downloads), "y\n2\n")
        fetch.assert_called_once()


if __name__ == "__main__":
    unittest.main()
