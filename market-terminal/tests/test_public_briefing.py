import unittest
from datetime import date

from app import public_briefing, publish
from app.briefing import MEDIA

BRIEFING = """# Daily briefing — Friday 1 January 2027

*Written by Claude (model).*

**Headline.**

## Needs your attention

- **Rates** Yields rose. ([Fed](https://fed.example/a))

## News

1. **[Story](https://news.example/s)** — Outlet, macro.  
   Why it matters.

## From podcasts

- **Show A** — [Checked](https://a.example)  
  Takeaway A.
  - Point A (at 1:02)
- **Show B** — [Unchecked](https://b.example) *(summary by the local model; Claude will redo it)*  
  Takeaway B.
  - Point B
- **Show C** — [Odd link](javascript:alert(1))  
  Takeaway C.

## Moves in your data

No new data points, revisions or unusual moves since the last briefing.

## Research ideas

- A private idea

## System health

No failed runs in the last 26 hours.
"""


class PublicBriefing(unittest.TestCase):
    def setUp(self):
        self.body = public_briefing.public_version(BRIEFING, "Headline.")

    def test_private_and_empty_sections_are_left_out(self):
        for private in ("Research ideas", "private idea", "System health", "failed runs", "Moves", "Written by"):
            self.assertNotIn(private, self.body)
        self.assertIn("## What matters today", self.body)
        self.assertIn("Why it matters.", self.body)

    def test_unknown_sections_are_private(self):
        self.assertNotIn("secret", public_briefing.public_version(BRIEFING + "\n## New section\n\nsecret\n", ""))

    def test_local_model_entries_are_left_out(self):
        self.assertNotIn("Show B", self.body)
        self.assertNotIn("Point B", self.body)
        self.assertIn("Point A", self.body)
        self.assertIn("Show C", self.body)

    def test_only_web_links_survive(self):
        self.assertNotIn("javascript", self.body)

    def test_every_source_section_is_public(self):
        for medium in MEDIA.values():
            self.assertIn(medium["heading"], public_briefing.PUBLIC_SECTIONS)

    def test_build_is_addressed_by_date(self):
        draft = {"id": 9, "kind": "briefing", "title": public_briefing.title_for(date(2027, 1, 1)), "sources": [],
                 "body": self.body, "metadata": {"briefing_date": "2027-01-01"}}
        piece = publish.build(draft, date(2027, 1, 2))
        self.assertEqual((piece["slug"], piece["published"], piece["standfirst"]), ("2027-01-01", "2027-01-01", "Headline."))
        self.assertEqual(piece["title"], "Daily briefing: Friday 1 January 2027")
        self.assertIn("<ul>\n<li>Point A", piece["html"])


if __name__ == "__main__":
    unittest.main()


def test_briefing_is_published_automatically(monkeypatch):
    from datetime import date
    from app import public_briefing as pb, publish, drafts
    calls = []
    monkeypatch.setattr(pb, "draft_for_website", lambda *a: 7)
    monkeypatch.setattr(pb, "public_version", lambda md, h: "## What matters today\nSomething.")
    monkeypatch.setattr(drafts, "set_status", lambda conn, i, status, note=None: calls.append((i, status)))
    monkeypatch.setattr(publish, "publish", lambda conn, i: calls.append((i, "published")) or "https://www.jacobjoseph.net/briefing/2027-01-02")
    assert pb.publish_automatically(None, date(2027, 1, 2), "md", "h", "claude").startswith("Published to the website")
    assert calls == [(7, "approved"), (7, "published")]
    monkeypatch.setattr(pb, "draft_for_website", lambda *a: None)
    assert "left alone" in pb.publish_automatically(None, date(2027, 1, 2), "md", "h", "claude")


def test_data_references_are_dropped_keeping_web_sources():
    from app.public_briefing import without_data_references
    text = "Rose. ([BleepingComputer](https://x.com/a); data: bank_incidents; [FB](https://y.com/b)) Fell. (data: a; data: b)"
    assert without_data_references(text) == "Rose. ([BleepingComputer](https://x.com/a); [FB](https://y.com/b)) Fell."


def test_moves_section_stays_private():
    from app.public_briefing import public_version
    md = "## News\n\n1. Item\n\n## Moves in your data\n\n- bank_incidents: new data\n"
    out = public_version(md, "Head")
    assert "bank_incidents" not in out and "## News" in out
