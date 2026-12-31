import unittest
from datetime import date

from app import distribution, drafting

SOURCES = [{"id": "doc1", "title": "BIS Papers: Stablecoin 101", "url": "https://bis/1", "text": "Supply reached 250 billion dollars."},
           {"id": "doc2", "title": "Odd Lots: Fed watcher", "url": "https://odd/2", "text": "Rates may fall."}]


class Drafting(unittest.TestCase):
    def test_sources_list_keeps_only_cited(self):
        body = drafting.append_sources("Supply reached $250bn [1].", SOURCES)
        self.assertIn("1. [BIS Papers: Stablecoin 101](https://bis/1)", body)
        self.assertNotIn("Odd Lots", body)

    def test_unsupported_numbers_flagged_with_sentence(self):
        flagged = drafting.flag_numbers("Supply reached $250bn [1]. It will hit $900bn by 2030 [27].", SOURCES)
        self.assertEqual(len(flagged), 1)
        self.assertIn("900", flagged[0])


class Distribution(unittest.TestCase):
    def test_next_slot_is_tuesday_or_thursday(self):
        self.assertEqual(distribution.next_slot(date(2027, 1, 1)), date(2027, 1, 5))  # Friday -> Tuesday
        self.assertEqual(distribution.next_slot(date(2027, 1, 7)), date(2027, 1, 7))  # Thursday stays

    def test_check_flags_length_and_new_numbers(self):
        answer = {"x_thread": ["x" * 290, "Supply hit $300bn."]}
        posts, problems = distribution.check(answer, "Supply reached 250 billion dollars.")
        self.assertEqual(len(posts), 2)
        self.assertTrue(any("X post 1 is 290" in p for p in problems))
        self.assertTrue(any("300" in p for p in problems))


    def test_substack_version_is_the_approved_text_unchanged(self):
        approved = "*Standfirst.*\n\n## Finding\n\nSupply reached $250bn [1].\n\n## Sources\n\n1. BIS"
        version = distribution.substack_version("Title", approved, "title")
        self.assertTrue(version.startswith(approved))
        self.assertIn("First published on [jacobjoseph.net](https://www.jacobjoseph.net/research/title)", version)


if __name__ == "__main__":
    unittest.main()
