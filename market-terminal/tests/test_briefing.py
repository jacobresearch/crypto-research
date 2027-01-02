import unittest
from datetime import date, datetime, timedelta, timezone

from app import briefing

NOW = datetime(2026, 12, 31, 7, tzinfo=timezone.utc)

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>
<item><title>Fed holds rates steady</title><link>https://example.com/fed</link>
<pubDate>Thu, 31 Dec 2026 05:00:00 GMT</pubDate><description>&lt;p&gt;The Fed held at 4.25%.&lt;/p&gt;</description></item>
<item><title>Old story</title><link>https://example.com/old</link><pubDate>Mon, 21 Dec 2026 05:00:00 GMT</pubDate></item>
<item><title>No date</title><link>https://example.com/nodate</link></item>
</channel></rss>"""


def item(title, source, hours_ago, link=None):
    return {"key": title, "title": title, "link": link or f"https://{source}/{hash(title)}", "source": source,
            "category": "macro", "published": (NOW - timedelta(hours=hours_ago)).isoformat(), "summary": ""}


class News(unittest.TestCase):
    def test_parse_feed_keeps_dated_items_in_window_and_strips_html(self):
        feed = {"name": "Example", "url": "u", "category": "macro", "access": "public"}
        items = briefing.parse_feed(feed, RSS, NOW - timedelta(hours=26), NOW)
        self.assertEqual([i["title"] for i in items], ["Fed holds rates steady"])
        self.assertEqual(items[0]["summary"], "The Fed held at 4.25%.")

    def test_headlines_access_drops_summary(self):
        feed = {"name": "Example", "url": "u", "category": "macro", "access": "headlines"}
        self.assertEqual(briefing.parse_feed(feed, RSS, NOW - timedelta(hours=26), NOW)[0]["summary"], "")

    def test_merge_duplicates_keeps_earliest_and_lists_others(self):
        merged = briefing.merge_duplicates([
            item("Stripe acquires stablecoin firm Bridge for $1.1bn", "Decrypt", 2),
            item("Stripe acquires stablecoin firm Bridge in $1.1bn deal", "The Block", 5),
            item("Nvidia unveils new robotics chip", "Ars", 1),
        ])
        self.assertEqual(len(merged), 2)
        self.assertEqual((merged[0]["source"], merged[0]["also_reported_by"]), ("The Block", ["Decrypt"]))


def daily(values, start=date(2026, 1, 1)):
    return [(start + timedelta(days=n), v) for n, v in enumerate(values)]


class Moves(unittest.TestCase):
    def test_new_point_and_revision_against_baseline(self):
        series = {"capex": [(date(2026, 6, 30), 40.0), (date(2026, 9, 30), 55.0)],
                  "supply": [(date(2026, 12, 31), 280.0)],
                  "same": [(date(2026, 12, 31), 1.0)]}
        baseline = {"capex": ["2026-06-30", 40.0], "supply": ["2026-12-31", 278.64], "same": ["2026-12-31", 1.0]}
        moves = briefing.find_moves(series, baseline)
        self.assertEqual([(m["signal"], m["kind"]) for m in moves], [("capex", "new data point"), ("supply", "revision")])
        self.assertIn("55.00", moves[0]["text"])

    def test_first_run_reports_only_unusual_moves(self):
        calm = [100 + (n % 2) * 0.1 for n in range(300)]
        self.assertEqual(briefing.find_moves({"yield": daily(calm), "q": daily([1.0, 2.0])}, {}), [])
        jump = calm + [calm[-1] + 5]
        moves = briefing.find_moves({"yield": daily(jump)}, {})
        self.assertEqual(moves[0]["kind"], "unusual move")


class SourceCheck(unittest.TestCase):
    news = [{"id": "n1", "title": "Coinbase revenue rose 45% to $2.1bn", "summary": "", "link": "l", "source": "s",
             "category": "crypto", "published": "2026-12-31T05:00", "also_reported_by": []}]
    moves = [{"id": "d1", "signal": "capex", "text": "capex: new data for 2026-09-30: 55.00, against 40.00."}]

    def test_keeps_supported_and_drops_unsupported_or_unknown(self):
        answer = {
            "headline": "Exchange revenue is recovering.",
            "priority": [{"title": "Coinbase", "detail": "Revenue rose 45%.", "cites": ["n1"]},
                         {"title": "Made up", "detail": "Volumes hit $9.7bn.", "cites": ["n1"]},
                         {"title": "Ghost", "detail": "Something.", "cites": ["n9"]}],
            "news": [{"id": "n1", "why_it_matters": "Revenue of 2.1 billion beats 2025."},
                     {"id": "n1", "why_it_matters": "duplicate"}],
            "moves": [{"id": "d1", "comment": "Up from 40 to 55."}],
            "research_ideas": [{"idea": "Compare exchange take rates.", "cites": ["n1", "d1"]}],
            "chart_idea": {"idea": "Capex share.", "cites": []},
        }
        clean, dropped = briefing.check_answer(answer, self.news, self.moves)
        self.assertEqual([p["title"] for p in clean["priority"]], ["Coinbase"])
        self.assertEqual(len(clean["news"]), 1)
        self.assertEqual(len(clean["moves"]), 1)
        self.assertEqual(len(clean["research_ideas"]), 1)
        self.assertIsNone(clean["chart_idea"])
        self.assertTrue(any("9.7" in d for d in dropped))
        self.assertTrue(any("n9" in d for d in dropped))

    def test_podcast_takeaways_checked_and_rendered(self):
        episode = {"id": "p1", "doc_id": 9, "source": "Milk Road", "title": "Bitcoin bottom?", "link": "https://ep",
                   "published": datetime(2026, 12, 31), "summary": "A guest says supply in profit is 40.8%.",
                   "insights": [{"kind": "prediction", "text": "He expects consensus by Q1.", "quote": "q", "seconds": "1976.7"}]}
        answer = {"headline": "", "priority": [], "news": [], "moves": [], "research_ideas": [], "chart_idea": None,
                  "podcasts": [{"id": "p1", "takeaway": "Supply in profit is at 40.8%.", "category": "Crypto"},
                               {"id": "p1", "takeaway": "duplicate"},
                               {"id": "p2", "takeaway": "unknown"}]}
        clean, dropped = briefing.check_answer(answer, self.news, self.moves, [episode])
        self.assertEqual(len(clean["podcasts"]), 1)
        self.assertEqual(len(dropped), 1)
        health = {"failed_runs": [], "stopped_signals": [], "current_signals": 3}
        text = briefing.render(date(2026, 12, 31), clean, self.news, self.moves, health, [], "w", [], [episode])
        self.assertIn("## From podcasts", text)
        self.assertIn("[Bitcoin bottom?](https://ep)", text)
        self.assertIn("(at 32:56)", text)
        self.assertIn("**Milk Road** · [Crypto](https://jacobjoseph.net/dashboards/crypto) — [Bitcoin bottom?]", text)
        other = [{"source": "Iced Coffee Hour", "title": "Is college worth it?", "link": "https://ich"}]
        text = briefing.render(date(2026, 12, 31), clean, self.news, self.moves, health, [], "w", [], [episode], other)
        self.assertIn("## Other podcast episodes", text)
        self.assertIn("- Iced Coffee Hour: [Is college worth it?](https://ich)", text)

    def test_talking_points_are_checked_rendered_and_kept_private(self):
        from app import public_briefing
        answer = {"headline": "", "priority": [], "news": [], "moves": [], "research_ideas": [], "chart_idea": None,
                  "talking_points": [
                      {"topic": "Coinbase results", "framework": "WSN", "cites": ["n1"],
                       "parts": ["Revenue rose 45%.", "Trading is recovering.", "Watch whether it holds."]},
                      {"topic": "Invented", "framework": "WSN", "cites": ["n1"],
                       "parts": ["Volumes hit $9.7bn.", "So what.", "Now what."]},
                      {"topic": "Wrong shape", "framework": "PREP", "cites": ["n1"], "parts": ["Only", "three", "parts"]}]}
        clean, dropped = briefing.check_answer(answer, self.news, self.moves)
        self.assertEqual([t["topic"] for t in clean["talking_points"]], ["Coinbase results"])
        self.assertEqual(len(dropped), 2)
        health = {"failed_runs": [], "stopped_signals": [], "current_signals": 3}
        text = briefing.render(date(2026, 12, 31), clean, self.news, self.moves, health, [], "w", [])
        self.assertIn("## How to talk about today", text)
        self.assertIn("    - **So what:** Trading is recovering.", text)
        self.assertNotIn("talk about", public_briefing.public_version(text, "Headline"))

    def test_render_links_and_escapes(self):
        clean, _ = briefing.check_answer({"headline": "Quiet [day]", "priority": [], "news": [
            {"id": "n1", "why_it_matters": "Matters <b>a lot</b>."}], "moves": [], "research_ideas": [],
            "chart_idea": None}, self.news, self.moves)
        health = {"failed_runs": [], "stopped_signals": [], "current_signals": 3}
        text = briefing.render(date(2026, 12, 31), clean, self.news, self.moves, health, [], "Written by test.", [])
        self.assertIn("**[Coinbase revenue rose 45% to $2.1bn](l)**", text)
        self.assertIn("Quiet \\[day\\]", text)
        self.assertIn("\\<b\\>", text)
        self.assertIn("Thursday 31 December 2026", text)


    def test_news_tagged_with_site_category(self):
        clean, _ = briefing.check_answer({"headline": "", "priority": [], "news": [
            {"id": "n1", "why_it_matters": "Matters.", "category": "Fintech"}], "moves": [], "research_ideas": [],
            "chart_idea": None}, self.news, self.moves)
        health = {"failed_runs": [], "stopped_signals": [], "current_signals": 3}
        text = briefing.render(date(2026, 12, 31), clean, self.news, self.moves, health, [], "w", [])
        self.assertIn("· [Fintech](https://jacobjoseph.net/dashboards/fintech).", text)
        self.assertEqual(briefing.category_tag({"category": "Other"}, "crypto"), "")
        self.assertEqual(briefing.category_tag({}, "quantum-computing"),
                         "[Quantum Computing](https://jacobjoseph.net/dashboards/quantum-computing)")


if __name__ == "__main__":
    unittest.main()


def test_dashboard_changes_render_by_sector_with_chart_links():
    from datetime import date
    from app.briefing import render
    moves = [{"id": "d1", "signal": "AI", "kind": "dashboard", "notable": ["turned negative"],
              "href": "https://www.jacobjoseph.net/dashboards/ai/financials#hyperscaler-free-cash-flow",
              "text": "Hyperscaler free cash flow: −$31.8B for Q3 2026; turned negative."},
             {"id": "d2", "signal": "capex", "text": "capex: new data for 2026-09-30: 55.00, against 40.00."}]
    answer = {"headline": "", "priority": [], "news": [], "podcasts": [], "newsletters": [], "reports": [],
              "moves": [{"id": "d1", "comment": "Spending now exceeds operating cash."}],
              "research_ideas": [], "chart_idea": None}
    health = {"failed_runs": [], "stopped_signals": [], "current_signals": 1}
    out = render(date(2027, 1, 2), answer, [], moves, health, [], "Written by Claude.", [])
    dash = out.split("## What changed in the dashboards")[1].split("## ")[0]
    assert "**AI**" in dash and "**Notable:** Hyperscaler free cash flow" in dash
    assert "Spending now exceeds operating cash. [Chart](https://www.jacobjoseph.net/dashboards/ai/financials" in dash
    assert "capex: new data" in out.split("## Moves in your data")[1]


def test_percentage_signals_carry_a_unit():
    from datetime import date
    from app.briefing import find_moves, with_unit
    assert with_unit("revenue_growth_yoy_coin", -34.95) == "-34.95%"
    assert with_unit("stablecoin_supply", 278.12) == "278.12"
    moves = find_moves({"revenue_growth_yoy_hood": [(date(2026, 6, 30), 32.25), (date(2026, 9, 30), 11.77)]},
                       {"revenue_growth_yoy_hood": ["2026-06-30", 32.25]})
    assert "11.77%" in moves[0]["text"] and "32.25%" in moves[0]["text"]


def test_rounded_percentages_pass_the_number_check():
    from app.briefing import unsupported_numbers
    assert not unsupported_numbers("growth fell from 32.3% to 11.8%", ["new data: 11.77%, against 32.25%"])


def test_house_views_are_listed_privately():
    from datetime import date
    from app.briefing import render
    from app.public_briefing import public_version
    answer = {"headline": "", "priority": [], "news": [], "podcasts": [], "newsletters": [], "reports": [],
              "moves": [], "research_ideas": [], "chart_idea": None}
    health = {"failed_runs": [], "stopped_signals": [], "current_signals": 1}
    views = [{"source": "ING Think", "title": "Hydrogen: 3 calls", "link": "https://think.ing.com/x",
              "insights": [{"kind": "finding", "text": "Projects advance but markets lag."},
                           {"kind": "statistic", "text": "Electrolyser orders fell 20% in 2026"}]}]
    out = render(date(2027, 1, 2), answer, [], [], health, [], "Written by Claude.", [], house_views=views)
    section = out.split("## House views")[1].split("## ")[0]
    assert "**ING Think:** [Hydrogen: 3 calls](https://think.ing.com/x). Projects advance but markets lag." in section
    assert "Electrolyser orders fell 20% in 2026." in section
    assert "House views" not in public_version(out, "")
    assert "ING Think" not in public_version(out, "")
