import unittest

from app import reports


class Reports(unittest.TestCase):
    pages = ["Introduction and methods for the study.",
             "Stablecoin market capitalisation reached 250 billion dollars by the end of the period in our sample.",
             "We project that tokenised deposits could account for 15 percent of payments by 2030 under our baseline."]

    def test_quote_found_on_stated_or_neighbouring_page(self):
        quote = "Stablecoin market capitalisation reached 250 billion dollars by the end"
        self.assertEqual(reports.on_page(quote, self.pages, 2), 2)
        self.assertEqual(reports.on_page(quote, self.pages, 3), 2)
        self.assertIsNone(reports.on_page(quote, self.pages, 1 + 5))

    def test_check_keeps_supported_statistics(self):
        answer = {"summary": "s", "categories": ["stablecoins", "bogus"], "research_ideas": [], "findings": [],
                  "statistics": [
                      {"statistic": "Stablecoins reached $250bn", "page": 2, "kind": "actual",
                       "quote": "Stablecoin market capitalisation reached 250 billion dollars by the end"},
                      {"statistic": "Tokenised deposits 15% of payments by 2030", "page": 3, "kind": "forecast",
                       "quote": "tokenised deposits could account for 15 percent of payments by 2030"},
                      {"statistic": "Stablecoins reached $300bn", "page": 2, "kind": "actual",
                       "quote": "Stablecoin market capitalisation reached 250 billion dollars by the end"},
                      {"statistic": "Invented figure of 40%", "page": 1, "kind": "estimate",
                       "quote": "this sentence is not anywhere in the report at all"}]}
        clean, dropped = reports.check(answer, self.pages)
        self.assertEqual([s["statistic"] for s in clean["statistics"]],
                         ["Stablecoins reached $250bn", "Tokenised deposits 15% of payments by 2030"])
        self.assertEqual(len(dropped), 2)
        self.assertEqual(clean["categories"], ["stablecoins"])

    def test_text_for_model_has_page_markers(self):
        self.assertIn("[p. 2] Stablecoin", reports.text_for_model(self.pages))


if __name__ == "__main__":
    unittest.main()
