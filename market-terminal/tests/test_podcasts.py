import contextlib
import io
import json
import unittest
from unittest import mock
from datetime import datetime, timezone

from app import documents, podcasts
from app.llm import LLMResult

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


DOC = {"id": 1, "source": "Show", "title": "Ep", "text": "t", "published_at": datetime(2026, 12, 31, tzinfo=timezone.utc),
       "metadata": {"publisher": "P", "description": ""}}


class Fallback(unittest.TestCase):
    def run_summarise(self, claude_fails, codex_works=False, **kwargs):
        claude = mock.Mock(side_effect=RuntimeError("usage limit") if claude_fails else None,
                           return_value=LLMResult("x", "claude", "sonnet", data={}))
        codex = mock.Mock(side_effect=None if codex_works else RuntimeError("Codex not found"),
                          return_value=LLMResult("z", "codex", "gpt", data={}))
        ollama = mock.Mock(return_value=LLMResult("y", "ollama", "qwen3:8b", data={}))
        gemini = mock.Mock(side_effect=RuntimeError("Gemini not found"))  # else a Mac with agy installed really calls it
        with mock.patch("app.llm.call_claude", claude), mock.patch("app.llm.call_codex", codex), \
             mock.patch("app.llm.call_gemini", gemini), mock.patch("app.llm.call_ollama", ollama):
            return podcasts.summarise(DOC, SEGMENTS, **kwargs), claude, ollama

    def test_codex_before_the_local_model(self):
        (result, error), _, ollama = self.run_summarise(True, codex_works=True)
        self.assertEqual(result.provider, "codex")
        self.assertIn("usage limit", error)
        ollama.assert_not_called()
        (result, _), claude, _ = self.run_summarise(False, codex_works=True, claude=False, allow_fallback=False)
        self.assertEqual(result.provider, "codex")
        claude.assert_not_called()

    def test_claude_first(self):
        (result, error), _, ollama = self.run_summarise(False)
        self.assertEqual((result.provider, error), ("claude", None))
        ollama.assert_not_called()

    def test_out_of_usage_falls_back_at_once(self):
        (result, error), _, _ = self.run_summarise(True)
        self.assertEqual(result.provider, "ollama")
        self.assertIn("usage limit", error)

    def test_rest_of_run_skips_claude(self):
        (result, _), claude, _ = self.run_summarise(False, claude=False)
        self.assertEqual(result.provider, "ollama")
        claude.assert_not_called()

    def test_redo_never_uses_local_model(self):
        with self.assertRaises(podcasts.ClaudeUnavailable):
            self.run_summarise(True, allow_fallback=False)


if __name__ == "__main__":
    unittest.main()


class ShowLookup(unittest.TestCase):
    RESULTS = [
        {"collectionName": "Founders", "artistName": "David Senra", "feedUrl": "https://a", "releaseDate": "2026-12-30"},
        {"collectionName": "Founders Club", "artistName": "Someone", "feedUrl": "https://b", "releaseDate": "2026-12-31"},
        {"collectionName": "The Founders Podcast", "artistName": "Other", "feedUrl": "https://c", "releaseDate": "2025-01-01"},
    ]

    def test_prefers_exact_title_and_publisher(self):
        self.assertEqual(podcasts.pick_show(self.RESULTS, "Founders", "David Senra")["feedUrl"], "https://a")
        self.assertIsNone(podcasts.pick_show(self.RESULTS, "Acquiring Minds"))

    def test_resolved_feeds_are_remembered(self):
        import tempfile
        from pathlib import Path
        cache = Path(tempfile.mkdtemp()) / "feeds.json"
        lookup = mock.Mock(return_value={"feed": "https://a", "title": "Founders", "artist": "David Senra", "last_episode": "2026-12-30"})
        shows = [{"name": "Founders", "search": "Founders", "publisher": "David Senra"}, {"name": "Old", "feed": "https://x"}]
        found, missing = podcasts.resolve_feeds(shows, cache, lookup=lookup)
        self.assertEqual([s["feed"] for s in found], ["https://a", "https://x"])
        podcasts.resolve_feeds(shows, cache, lookup=lookup)
        self.assertEqual(lookup.call_count, 1)
        _, missing = podcasts.resolve_feeds([{"name": "Gone", "search": "Gone"}], cache,
                                            lookup=mock.Mock(side_effect=LookupError("none")))
        self.assertEqual(missing[0]["show"], "Gone")


class Screening(unittest.TestCase):
    def test_low_scores_are_skipped_and_always_shows_kept(self):
        rows = [(1, "All-In", "Politics and tariffs", ""), (2, "BG2", "Inference economics", ""),
                (3, "Core Show", "Anything", "")]
        cur = mock.MagicMock()
        cur.fetchall.return_value = rows
        conn = mock.MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur
        reply = LLMResult("", "ollama", "qwen", data={"items": [{"id": "e1", "score": 2}, {"id": "e2", "score": 5}]})
        with mock.patch("app.llm.call_ollama", return_value=reply) as ollama:
            scored, kept = podcasts.screen(conn, frozenset({"Core Show"}))
        self.assertEqual((scored, kept), (3, 2))
        self.assertNotIn("Core Show", ollama.call_args.args[0])
        updates = [c.args[1] for c in cur.execute.call_args_list[1:]]
        self.assertIn((json.dumps({"relevance": 2}), False, False, 1), updates)
        self.assertIn((json.dumps({"relevance": 5}), True, True, 2), updates)

    def test_screening_failure_leaves_episodes_to_transcribe(self):
        cur = mock.MagicMock()
        cur.fetchall.return_value = [(1, "All-In", "Episode", "")]
        conn = mock.MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur
        with mock.patch("app.llm.call_ollama", side_effect=ConnectionError("down")), \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(podcasts.screen(conn), (0, 0))
