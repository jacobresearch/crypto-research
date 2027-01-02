import unittest
from datetime import datetime, timezone

from app import newsletters as nl

RSS = b"""<?xml version="1.0"?><rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>
<item><title>Stablecoins eat payments</title><link>https://n/1</link><pubDate>Thu, 31 Dec 2026 05:00:00 GMT</pubDate>
<content:encoded><![CDATA[<p>""" + b"word " * 400 + b"""Stablecoin settlement volume will overtake card networks by the end of 2028 in my view.</p>]]></content:encoded></item>
<item><title>Paid post</title><link>https://n/2</link><pubDate>Thu, 31 Dec 2026 06:00:00 GMT</pubDate><description>Only a teaser here.</description></item>
<item><title>Old</title><link>https://n/3</link><pubDate>Mon, 01 Dec 2026 05:00:00 GMT</pubDate><description>x</description></item>
</channel></rss>"""


class Newsletters(unittest.TestCase):
    def test_posts_in_window_marks_previews(self):
        posts = nl.posts_in({"name": "N", "categories": ["payments"]}, RSS, datetime(2026, 12, 28, tzinfo=timezone.utc))
        self.assertEqual([p["title"] for p in posts], ["Stablecoins eat payments", "Paid post"])
        self.assertEqual([p["preview_only"] for p in posts], [False, True])

    def test_check_keeps_only_quotes_in_the_post(self):
        text = "Our view: stablecoin settlement volume will overtake card networks by the end of 2028 in my view."
        answer = {"thesis": "t", "summary": "s", "categories": ["stablecoins", "bogus"], "companies": [], "research_ideas": [],
                  "evidence": [{"point": "Invented.", "quote": "card networks are collapsing under regulatory pressure everywhere"}],
                  "predictions": [{"point": "The author expects stablecoins to overtake cards by 2028.",
                                   "quote": "stablecoin settlement volume will overtake card networks by the end of 2028"}]}
        clean, dropped = nl.check(answer, text)
        self.assertEqual((len(clean["evidence"]), len(clean["predictions"])), (0, 1))
        self.assertEqual(clean["categories"], ["stablecoins"])
        self.assertEqual(len(dropped), 1)


if __name__ == "__main__":
    unittest.main()



def test_polite_get_retries_once_after_a_429_and_archives_stop_for_the_night():
    from unittest import mock
    from datetime import datetime, timezone
    from app import newsletters

    class R:
        def __init__(self, code, headers=None):
            self.status_code, self.headers = code, headers or {}
    calls = [R(429, {"Retry-After": "0"}), R(200)]
    with mock.patch.object(newsletters.time, "sleep") as sleep:
        assert newsletters.polite_get("u", get=lambda url, **k: calls.pop(0)).status_code == 200
    assert sleep.called
    newsletters.archive_refused.clear()
    feed = {"name": "x", "feed": "https://x.substack.com/feed"}
    since = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert newsletters.archive_posts(feed, since, get=lambda *a, **k: R(429)) == []
    assert newsletters.archive_refused.is_set()
    called = []
    assert newsletters.archive_posts(feed, since, get=lambda *a, **k: called.append(1)) == [] and not called
    newsletters.archive_refused.clear()
