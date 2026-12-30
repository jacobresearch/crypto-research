import unittest
from datetime import date

from app.ingestion import models_dev as md

TODAY = date(2026, 12, 30)


def data(output=10):
    return {
        "openai": {
            "models": {
                "gpt-x": {
                    "name": "GPT-X",
                    "family": "gpt",
                    "cost": {"input": 2.5, "output": output, "cache_read": 1.25},
                    "limit": {"context": 128000, "output": 16384},
                    "reasoning": True,
                },
                "unpriced": {"name": "No price"},
            }
        },
        "openrouter": {"models": {"openai/gpt-x": {"name": "GPT-X", "cost": {"input": 3, "output": 12}}}},
    }


class BuildListings(unittest.TestCase):
    def test_priced_listings_and_first_party(self):
        listings = md.build_listings(data())
        self.assertEqual([(l["provider"], l["model_id"], l["first_party"]) for l in listings],
                         [("openai", "gpt-x", True), ("openrouter", "openai/gpt-x", False)])
        gpt = listings[0]
        self.assertEqual((gpt["input_per_million"], gpt["output_per_million"], gpt["context_window"]), (2.5, 10.0, 128000))
        self.assertEqual(gpt["cost"]["cache_read"], 1.25)

    def test_fingerprint_follows_details(self):
        same = md.build_listings(data())[0]["fingerprint"]
        self.assertEqual(md.build_listings(data())[0]["fingerprint"], same)
        self.assertNotEqual(md.build_listings(data(output=8))[0]["fingerprint"], same)


class Plan(unittest.TestCase):
    def test_unchanged_moves_on_changed_inserts(self):
        first = md.build_listings(data())
        latest = {(l["provider"], l["model_id"]): (i, l["fingerprint"]) for i, l in enumerate(first, 1)}
        inserts, unchanged = md.plan(md.build_listings(data(output=8)), latest, TODAY)
        self.assertEqual([(l["provider"], l["output_per_million"]) for l in inserts], [("openai", 8.0)])
        self.assertEqual(unchanged, [2])

    def test_new_listing_inserts(self):
        inserts, unchanged = md.plan(md.build_listings(data()), {}, TODAY)
        self.assertEqual((len(inserts), unchanged), (2, []))


class FindProblems(unittest.TestCase):
    def listing(self, provider="openai", price=1.0):
        return {"provider": provider, "model_id": "m", "first_party": provider in md.FIRST_PARTY,
                "input_per_million": price, "output_per_million": price}

    def test_checks(self):
        providers = sorted(md.FIRST_PARTY)
        good = [self.listing(providers[i % len(providers)]) for i in range(4000)]
        self.assertEqual(md.find_problems(good, 4000), [])
        for bad, seen, expected in (
            (good[:10], None, "only 10 priced"),
            ([self.listing("openai") for _ in range(4000)], None, "first-party providers"),
            (good[1:] + [self.listing(price=-1)], None, "out of range"),
            (good, 8000, "dropped from 8000"),
        ):
            self.assertIn(expected, " ".join(md.find_problems(bad, seen)))


if __name__ == "__main__":
    unittest.main()
