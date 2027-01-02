import os
from datetime import datetime, timedelta, timezone

import pytest

os.environ.setdefault("DATABASE_URL", "postgresql://localhost/test")

from app import briefing, house_views as hv, public_briefing  # noqa: E402
from app.api import main as api  # noqa: E402

NOW = datetime(2027, 1, 2, 9, tzinfo=timezone.utc)
SINCE = NOW - timedelta(days=30)
WORDS = "Capital spending on data centres is expected to reach 900 billion dollars in 2027. " * 15


def article(**changes):
    return {"title": "T", "url": "https://x.com/a", "abstract": "", "published": NOW - timedelta(days=3), "pages": [WORDS], **changes}


def test_kind_is_not_read_by_anything_public():
    assert hv.KIND not in api.LIBRARY_KINDS
    assert hv.KIND not in briefing.MEDIA
    assert "House views" not in public_briefing.PUBLIC_SECTIONS
    from pathlib import Path
    assert hv.KIND not in (Path(hv.__file__).parent / "drafting.py").read_text()


def test_every_publisher_is_complete():
    import re
    publishers = hv.load_publishers()
    assert len({p["name"] for p in publishers}) == len(publishers) >= 30
    for p in publishers:
        assert sum(k in p for k in ("sitemap", "page", "feed")) == 1, p["name"]
        re.compile(p["match"]), re.compile(p.get("exclude", ""))


ROBOTS = """User-agent: *
Disallow: ;
Disallow: /private/
Allow: /private/open/
Disallow: /*.axd
Disallow: /end$

User-agent: ClaudeBot
User-agent: GPTBot
Disallow: /

User-agent: *
Disallow: /extra/
"""


@pytest.mark.parametrize("path, allowed", [
    ("/insights/a", True), ("/private/a", False), ("/private/open/a", True), ("/x/y.axd", False),
    ("/end", False), ("/ending", True), ("/extra/a", False)])
def test_robots(path, allowed):
    assert hv.robots_allow(hv.robots_rules(ROBOTS), hv.AGENT, "https://x.com" + path) is allowed


def test_site_closed_to_claudebot_is_not_read(monkeypatch):
    class Reply:
        ok, status_code, text = True, 200, ROBOTS
    site = hv.Site()
    monkeypatch.setattr(site, "_fetch", lambda url: Reply())
    with pytest.raises(PermissionError):
        site.get("https://x.com/insights/a")


def test_sitemap_order_and_undated():
    xml = b"""<urlset><url><loc>https://x.com/old</loc><lastmod>2026-01-01</lastmod></url>
    <url><loc>https://x.com/a</loc><lastmod>2026-12-20T00:00</lastmod></url><url><loc> https://x.com/none </loc></url>
    <url><loc>https://x.com/b</loc><lastmod>2026-12-30</lastmod></url></urlset>"""
    assert hv.from_sitemap(xml, SINCE) == [{"url": "https://x.com/b", "undated": False}, {"url": "https://x.com/a", "undated": False},
                                           {"url": "https://x.com/none", "undated": True}]


@pytest.mark.parametrize("text, day", [
    ("2026-12-18T10:00:00Z", "2026-12-18"), ("Published 18 December 2026 by", "2026-12-18"), ("Dec. 8, 2026", "2026-12-08"),
    ("September 3rd, 2026", "2026-09-03"), ("31 February 2026", None), ("01/02/2026", None), ("Outlook 2027", None)])
def test_dates(text, day):
    found = hv.parse_date(text)
    assert (f"{found:%Y-%m-%d}" if found else None) == day


def test_article_page():
    html = f"""<html><head><meta property="og:title" content="Crypto derivatives | EY - US"><meta name="description" content="Opening">
    <script type="application/ld+json">{{"dateModified":"2027-01-01","datePublished":"2026-12-10"}}</script></head>
    <body><nav>Menu Products Funds</nav><h1>Financial Services</h1><main><p>{WORDS}</p><a href="/r.pdf">PDF</a></main><footer>Legal</footer></body></html>"""
    a = hv.read_html(html, "https://x.com/a/b")
    assert a["title"] == "Crypto derivatives" and f"{a['published']:%Y-%m-%d}" == "2026-12-10" and a["pdf"] == "https://x.com/r.pdf"
    assert "Menu" not in a["text"] and "Legal" not in a["text"] and a["text"].startswith("Capital spending")


def test_why_not():
    assert hv.why_not(article(), SINCE, NOW) is None
    assert "before the last" in hv.why_not(article(published=NOW - timedelta(days=60)), SINCE, NOW)
    assert hv.why_not(article(published=None), SINCE, NOW) == "no publication date"
    assert "future" in hv.why_not(article(published=NOW + timedelta(days=5)), SINCE, NOW)
    assert "too little" in hv.why_not(article(pages=["Menu"]), SINCE, NOW)


def run_look(monkeypatch, seen, known=frozenset()):
    listed = [{"url": "https://x.com/old", "on_page": True}, {"url": "https://x.com/new", "on_page": True}]
    monkeypatch.setattr(hv, "candidates", lambda *a: listed)
    monkeypatch.setattr(hv, "read", lambda site, c: article(url=c["url"], published=None))
    return hv.look({"name": "P"}, set(known), seen, SINCE, NOW)


def test_undated_article_is_kept_only_if_it_appeared_since_the_last_run(monkeypatch):
    first = run_look(monkeypatch, None)
    assert [why for _, why in first["found"]] == ["no publication date"] * 2
    assert first["seen"] == {"https://x.com/old", "https://x.com/new"}
    later = run_look(monkeypatch, {"https://x.com/old"})
    assert [(a["url"], why, a.get("first_seen")) for a, why in later["found"]] == [
        ("https://x.com/old", "no publication date", None), ("https://x.com/new", None, True)]


def test_undated_sitemap_is_only_a_baseline_on_the_first_run(monkeypatch):
    monkeypatch.setattr(hv, "candidates", lambda *a: [{"url": "https://x.com/a", "undated": True}])
    monkeypatch.setattr(hv, "read", lambda *a: pytest.fail("nothing should be opened"))
    assert hv.look({"name": "P"}, set(), None, SINCE, NOW)["seen"] == {"https://x.com/a"}


def test_refusal_stops_the_site(monkeypatch):
    import requests
    calls = []

    def refuse(site, c):
        calls.append(c)
        raise requests.HTTPError(response=type("R", (), {"status_code": 403})())
    monkeypatch.setattr(hv, "candidates", lambda *a: [{"url": f"https://x.com/{i}"} for i in range(5)])
    monkeypatch.setattr(hv, "read", refuse)
    result = hv.look({"name": "P"}, set(), None, SINCE, NOW)
    assert len(calls) == 1 and "refused (403)" in result["errors"][0]


def test_choose_limits_each_publisher():
    waiting = [{"source": "A", "n": i} for i in range(6)] + [{"source": "B", "n": 9}]
    assert [d["n"] for d in hv.choose(waiting)] == [0, 1, 2, 9]
    assert len(hv.choose(waiting, 2)) == 2


def test_index_pages_are_left_out():
    teasers = "<p>" + WORDS + "</p>Filter by topic <p>One</p><a>Discover more</a><p>Two</p><a>Discover more</a>"
    links = "".join(f"<a href='/{i}'>A long headline about the economy and markets number {i}</a>" for i in range(30))
    for body in (teasers, links + "<p>Short</p>"):
        a = hv.read_html(f"<html><body><main>{body}</main></body></html>", "https://x.com/a")
        assert a["index"] and "index page" in hv.why_not(article(index=a["index"]), SINCE, NOW)
    related = f"<p>{WORDS}</p><a href='/b'>Read more</a><a href='/c'>Read more</a>"
    assert not hv.read_html(f"<html><body><main>{related}</main></body></html>", "https://x.com/a")["index"]


def test_opening_skips_menus():
    a = hv.read_html(f"<html><body><main><p>Capabilities</p><p>Funds</p><p>{WORDS}</p></main></body></html>", "https://x.com/a")
    assert a["opening"].startswith("Capital spending")


@pytest.mark.parametrize("entry, kept", [
    ({"score": 5, "type": "research", "sectors": ["ai"]}, True), ({"score": 4, "type": "outlook", "sectors": ["macro"]}, True),
    ({"score": 5, "type": "research", "sectors": []}, False), ({"score": 5, "type": "event", "sectors": ["ai"]}, False),
    ({"score": 5, "type": "index", "sectors": ["ai"]}, False), ({"score": 3, "type": "research", "sectors": ["ai"]}, False)])
def test_screening_is_strict(entry, kept):
    assert hv.passes(entry) is kept


def test_outlooks_and_sectors_come_first():
    def doc(title, sectors, score=5, day=1, page_type="research"):
        return {"title": title, "published_at": NOW - timedelta(days=day), "metadata": {"sectors": sectors, "relevance": score, "page_type": page_type}}
    docs = [doc("Rates in brief", ["macro"]), doc("Stablecoins in treasury", ["stablecoins"], 4, 9),
            doc("2027 Outlook", ["macro"], 5, 20, "outlook"), doc("AI power: the year ahead 2027", ["ai", "energy"], 4, 25)]
    assert [d["title"] for d in hv.in_order(docs, NOW)] == [
        "AI power: the year ahead 2027", "2027 Outlook", "Stablecoins in treasury", "Rates in brief"]
    assert not hv.is_outlook("2026 Outlook", "outlook", NOW)
    assert hv.is_outlook("2028 Outlook", "outlook", NOW.replace(month=11))


def reply(monkeypatch, **data):
    from app import llm
    answer = {"summary": "S", "categories": ["ai"], "findings": [], "statistics": [], "research_ideas": [], "page_type": "article", **data}
    seen = {}

    def call(prompt, system, schema=None, public=False, **_):
        seen.update(system=system, schema=schema, public=public)
        return llm.LLMResult(text="", provider="claude", model="m", data=answer)
    monkeypatch.setattr(llm, "call_trusted", call)
    return seen


def test_summary_has_a_speaking_framework_and_stays_off_gemini(monkeypatch):
    from app import frameworks
    talk = {"framework": "WSN", "parts": ["Spending may reach 900 billion dollars in 2027.", "It matters.", "Who pays?"]}
    seen = reply(monkeypatch, talk=talk)
    answer, _, _ = hv.summarise("T", "P", [WORDS])
    assert answer["talk"] == talk
    assert frameworks.GUIDE in seen["system"] and seen["schema"]["properties"]["talk"] == frameworks.TALK_SCHEMA
    assert "talk" in seen["schema"]["required"] and seen["public"] is False
    reply(monkeypatch, talk={**talk, "parts": ["It reaches 950 billion.", "a", "b"]})
    assert hv.summarise("T", "P", [WORDS])[0]["talk"] is None


def test_page_the_model_calls_an_index_is_dropped(monkeypatch):
    reply(monkeypatch, page_type="index")
    with pytest.raises(hv.NotAnArticle):
        hv.summarise("T", "P", [WORDS])


def test_terminal_and_tagging_know_the_kind():
    from app import tagging, terminal
    assert hv.KIND in tagging.KINDS and hv.KIND in terminal.TALK_KINDS
    assert ("/views", "Articles") in terminal.NAV
    assert all((p, terminal.LIBRARY_PAGES[p]["title"]) in terminal.NAV for p in terminal.LIBRARY_PAGES)


def test_view_card_escapes_and_shows_the_talk():
    from app import terminal
    meta = {"summary": {"talk": {"framework": "WSN", "parts": ["a", "b", "c"]}}}
    card = terminal.view_card("P<", "T<script>", "javascript:x", NOW, ["AI"], "S", meta,
                              [{"kind": "statistic", "text": "f", "quote": "q", "where": None, "type": "prediction"}])
    assert "<script>" not in card and "javascript" not in card and "So what" in card and "forecast" in card


def test_score_matches_entries_to_articles():
    class Reply:
        data = {"items": [{"id": "r2", "score": 5, "type": "research", "sectors": ["ai"]}, {"id": "r9", "score": 5}, {"id": "r1", "score": "x"}]}
    rows = [(11, "A", "T1", "x"), (12, "B", "T2", None)]
    assert list(hv.score(rows, "s", {}, lambda *a, **k: Reply())) == [12]
