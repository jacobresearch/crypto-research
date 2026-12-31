import unittest

from app import production


class Production(unittest.TestCase):
    def test_spoken_text_strips_citations_markdown_and_notes(self):
        body = "## Script\n\nFirst, **stablecoins** grew [1][2]. Then rates rose [3].\n\n## Show notes\n\n- Topic [1]"
        self.assertEqual(production.spoken_text(body), "First, stablecoins grew. Then rates rose.")


if __name__ == "__main__":
    unittest.main()
