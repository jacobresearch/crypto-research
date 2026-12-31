import unittest
from datetime import datetime, timezone

from app import documents, podcasts

SEGMENTS = [
    {"start": 0.0, "end": 5.0, "text": "Welcome to the show."},
    {"start": 65.0, "end": 70.0, "text": "I think stablecoin supply will double"},
    {"start": 70.0, "end": 75.0, "text": "to 500 billion by the end of 2027, honestly."},
    {"start": 3725.0, "end": 3730.0, "text": "Tokenized treasuries are the real story here for banks."},
]

RSS = b"""<?xml version="1.0"?><rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"><channel>
<item><title>New episode</title><link>https://show/1</link><guid>g1</guid><pubDate>Thu, 31 Dec 2026 05:00:00 GMT</pubDate>
<enclosure url="https://cdn/ep1.mp3?x=1" type="audio/mpeg" length="1"/><itunes:duration>1:02:03</itunes:duration></item>
<item><title>Too old</title><guid>g2</guid><pubDate>Mon, 01 Dec 2026 05:00:00 GMT</pubDate><enclosure url="https://cdn/ep2.mp3" type="audio/mpeg"/></item>
<item><title>No audio</title><guid>g3</guid><pubDate>Thu, 31 Dec 2026 05:00:00 GMT</pubDate></item>
</channel></rss>"""


class Discovery(unittest.TestCase):
    def test_episodes_in_window_with_audio(self):
        show = {"name": "Show", "feed": "f", "categories": ["crypto"], "publisher": "P"}
        eps = podcasts.episodes_in(show, RSS, datetime(2026, 12, 28, tzinfo=timezone.utc))
        self.assertEqual([e["title"] for e in eps], ["New episode"])
        self.assertEqual(eps[0]["duration"], 3723)

    def test_skip_titles(self):
        show = {"name": "Show", "feed": "f", "skip_titles": ["^replay"]}
        self.assertTrue(podcasts.skipped(show, "REPLAY: An old interview [2019]"))
        self.assertFalse(podcasts.skipped(show, "Why we replay old ideas"))
        self.assertEqual(podcasts.episodes_in(dict(show, skip_titles=["^New"]), RSS, datetime(2026, 12, 28, tzinfo=timezone.utc)), [])

    def test_dedupe_key_ignores_query_string(self):
        self.assertEqual(documents.dedupe_key("p", "https://cdn/ep1.mp3?x=1"), documents.dedupe_key("p", "https://cdn/ep1.mp3?y=2"))
        self.assertNotEqual(documents.dedupe_key("p", "https://cdn/ep1.mp3"), documents.dedupe_key("p", "https://cdn/ep2.mp3"))


class Quotes(unittest.TestCase):
    def test_locates_quote_across_segments_ignoring_punctuation(self):
        self.assertEqual(podcasts.locate("I think stablecoin supply will double to 500 billion", SEGMENTS), 65.0)
        self.assertEqual(podcasts.locate("tokenized Treasuries are the real story here", SEGMENTS), 3725.0)

    def test_trimmed_middle_still_found_by_its_start(self):
        quote = "I think stablecoin supply will double to 500 billion ... honestly something else entirely here"
        self.assertEqual(podcasts.locate(quote, SEGMENTS), 65.0)

    def test_invented_or_short_quote_not_found(self):
        self.assertIsNone(podcasts.locate("banks will abandon treasuries entirely by next year", SEGMENTS))
        self.assertIsNone(podcasts.locate("the real story", SEGMENTS))

    def test_check_summary(self):
        answer = {"summary": "s", "categories": ["stablecoins", "nonsense"], "insights": [
            {"kind": "prediction", "point": "The guest expects supply to reach $500bn by 2027.", "speaker": "G",
             "quote": "stablecoin supply will double to 500 billion by the end of 2027", "companies": []},
            {"kind": "data", "point": "Supply is $300bn today.", "speaker": "G",
             "quote": "stablecoin supply will double to 500 billion by the end of 2027", "companies": []},
            {"kind": "insight", "point": "Made up.", "speaker": "G", "quote": "this sentence was never said on the show", "companies": []},
        ], "research_ideas": []}
        clean, dropped = podcasts.check_summary(answer, SEGMENTS)
        self.assertEqual([i["seconds"] for i in clean["insights"]], [65.0])
        self.assertEqual(clean["categories"], ["stablecoins"])
        self.assertEqual(len(dropped), 2)

    def test_timestamp_and_model_transcript(self):
        self.assertEqual(podcasts.timestamp(3725), "1:02:05")
        self.assertEqual(podcasts.timestamp(65), "1:05")
        text = podcasts.transcript_for_model(SEGMENTS, "")
        self.assertIn("[0:00] Welcome", text)
        self.assertIn("[1:05] I think", text)
        self.assertNotIn("[1:10]", text)


if __name__ == "__main__":
    unittest.main()
