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
