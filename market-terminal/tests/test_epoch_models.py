import unittest
from datetime import date

from app.ingestion import epoch_models as em

TODAY = date(2026, 12, 30)


def models(count=350, **last):
    rows = [{"name": f"m{i}", "date": "2026-12-01", "compute": 1e24} for i in range(count)]
    rows[-1].update(last)
    return {"models": rows}


class Developer(unittest.TestCase):
    def test_groups(self):
        for org, expected in {
            "Google DeepMind,Google Research": "Google",
            "DeepMind": "Google",
            "DeepSeek": "DeepSeek",
            "Facebook AI Research": "Meta",
            "University of Washington,Meta AI": "Meta",
            "Mistral AI,Nvidia": "Other",
            "": "Other",
        }.items():
            self.assertEqual(em.developer(org), expected, org)


class BuildMetadata(unittest.TestCase):
    def test_filters_and_counts(self):
        head = (
            "Model,Organization,Publication date,Training compute (FLOP),Confidence,Parameters,"
            "Training compute cost (2023 USD),Training dataset size (total),Domain,"
            "Training time (hours),Frontier model\n"
        )
        text = head + (
            "Old,OpenAI,2017-01-01,1e20,Likely,,,,Language,,\n"
            "A,OpenAI,2026-09-03,9.4e+26,Likely,,,,Language,,True\n"
            "B,Anthropic,2026-10-01,,Likely,,,,Language,,\n"
            'D,xAI,2019-01-01,1e22,Likely,,,"2167,36000",Language,,\n'
            "C,Mistral AI,2020-01-01,1.23456e22,Confident,7e9,1000000,2e12,Vision,10,\n"
        )
        result = em.build_metadata(text, TODAY)
        self.assertEqual([m["name"] for m in result["models"]], ["D", "C", "A"])
        self.assertNotIn("dataset", result["models"][0])
        self.assertEqual(result["models"][1]["compute"], 1.23e22)
        self.assertNotIn("parameters", result["models"][2])
        self.assertNotIn("tokens", result["models"][1])
        self.assertEqual((result["recent_with_compute"], result["recent_total"]), (1, 2))


class FindProblems(unittest.TestCase):
    def test_good(self):
        self.assertEqual(em.find_problems(models(), models(), TODAY), [])

    def test_bad(self):
        for data, stored, expected in (
            (models(10), None, "only 10"),
            (models(compute=1e40), None, "out of range"),
            (models(date="2027-05-01"), None, "future"),
            (models(310), models(400), "dropped from 400"),
        ):
            self.assertIn(expected, " ".join(em.find_problems(data, stored, TODAY)))
        self.assertIn("newest", " ".join(em.find_problems(models(), None, date(2027, 12, 1))))


if __name__ == "__main__":
    unittest.main()
