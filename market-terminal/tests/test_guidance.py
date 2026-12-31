import unittest

from app import guidance


class Guidance(unittest.TestCase):
    def test_outlook_passages_skip_boilerplate_and_keep_context(self):
        text = ("Revenue grew 10% to $8.6 billion. Outlook: For the fourth quarter of 2026 we expect revenue of $9.0 billion "
                "to $9.2 billion. Thank you. This release contains forward-looking statements; we expect 2027 to differ.")
        passages = guidance.outlook_passages(text)
        self.assertIn("$9.0 billion to $9.2 billion", passages)
        self.assertIn("Revenue grew 10%", passages)  # context sentence
        self.assertNotIn("forward-looking", passages)

    def test_check_requires_quote_and_numbers(self):
        text = "For the fourth quarter of 2026 we expect revenue of $9.0 billion to $9.2 billion, and EPS of $1.37."
        answer = {"guidance": [
            {"metric": "Revenue", "period": "Q4 2026", "low": 9.2, "high": 9.0, "unit": "usd_billions", "basis": "GAAP",
             "quote": "we expect revenue of $9.0 billion to $9.2 billion"},
            {"metric": "EPS", "period": "Q4 2026", "low": 1.40, "high": 1.40, "unit": "usd_per_share", "basis": "GAAP",
             "quote": "we expect revenue of $9.0 billion to $9.2 billion, and EPS of $1.37"},
            {"metric": "Capex", "period": "2027", "low": 5, "high": 6, "unit": "usd_billions", "basis": "GAAP",
             "quote": "capital expenditure will be five to six billion dollars next year"}]}
        kept, dropped = guidance.check(answer, text)
        self.assertEqual([(k["metric"], k["low"], k["high"]) for k in kept], [("Revenue", 9.0, 9.2)])
        self.assertEqual(len(dropped), 2)

    def test_period_keys(self):
        self.assertEqual(guidance.period_key("4Q'26", "1231"), "2026-Q4")
        self.assertEqual(guidance.period_key("Q1 2027", "1231"), "2027-Q1")
        self.assertEqual(guidance.period_key("first quarter of 2027", ""), "2027-Q1")
        self.assertIsNone(guidance.period_key("FY'26", "1231"))
        self.assertIsNone(guidance.period_key("Q1 fiscal 2027", "0630"))  # fiscal quarters are not calendar quarters

    def test_verdict(self):
        self.assertEqual([guidance.verdict(a, 9.0, 9.2) for a in (8.9, 9.1, 9.3)], ["below", "within", "above"])


if __name__ == "__main__":
    unittest.main()
