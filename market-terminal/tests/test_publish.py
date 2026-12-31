import unittest
from datetime import date

from app import publish


class Publish(unittest.TestCase):
    def test_slug_ends_on_a_whole_word(self):
        slug = publish.slugify("A stablecoin dollar is not automatically a new dollar of demand for government debt")
        self.assertEqual(slug, "a-stablecoin-dollar-is-not-automatically-a-new-dollar-of-demand-for-government")
        self.assertEqual(publish.slugify("Short title!"), "short-title")

    def test_build_splits_standfirst_and_escapes_html(self):
        draft = {"id": 7, "kind": "article", "title": "Stablecoins and bills", "sources": [], "metadata": {},
                 "body": "*Reserve rules decide where the money lands.*\n\n## Finding\n\nSee <script>x</script> [1]."}
        piece = publish.build(draft, date(2027, 1, 5))
        self.assertEqual(piece["standfirst"], "Reserve rules decide where the money lands.")
        self.assertIn("<h2>Finding</h2>", piece["html"])
        self.assertNotIn("<script>", piece["html"])
        self.assertEqual((piece["date"], piece["slug"]), ("5 Jan 2027", "stablecoins-and-bills"))


if __name__ == "__main__":
    unittest.main()
