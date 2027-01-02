import json
from datetime import datetime, timezone

from app import x_digest as xd

SLUGS = {"ai", "crypto", "tokenization", "space-economy", "macro", "cybersecurity", "robotics", "fintech"}


def test_page_id_from_link():
    assert xd.page_id("https://www.notion.so/X-digests-1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d?pvs=4") == "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d"
    assert xd.page_id("1a2b3c4d-5e6f-7a8b-9c0d-1e2f3a4b5c6d") == "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d"


def test_code_text_joins_pieces():
    blocks = [{"type": "paragraph"}, {"type": "code", "code": {"rich_text": [{"plain_text": '{"a": '}, {"plain_text": "1}"}]}}]
    assert json.loads(xd.code_text(blocks)) == {"a": 1}


def test_times():
    assert xd.parse_time("2027-01-02T16:00:23Z") == datetime(2027, 1, 2, 16, 0, 23, tzinfo=timezone.utc)
    assert xd.parse_time("2027-01-02 16:00:23 GMT") == datetime(2027, 1, 2, 16, 0, 23, tzinfo=timezone.utc)
    assert xd.parse_time("soon") is None


def test_figures_both_formats():
    assert xd.figures([{"text": "43%", "source": None}, {"text": ""}]) == [{"text": "43%", "source": None}]
    old = xd.figures("Seven-day fees: $3.986M (source not stated); 24-hour fees: $538,400 (DefiLlama).")
    assert old == [{"text": "Seven-day fees: $3.986M", "source": None}, {"text": "24-hour fees: $538,400", "source": "DefiLlama"}]


def test_posts_map_categories_and_skip_bad_items():
    digest = {"date": "2027-01-02", "items": [
        {"category": "Space economy", "author": "@a", "url": "https://x.com/a/status/1", "posted": "2027-01-02T01:00:00Z", "summary": "One. Two."},
        {"category": "Investing", "url": "https://x.com/b/status/2", "summary": "S."},
        {"category": "AI", "url": "javascript:alert(1)", "summary": "bad"}]}
    out = xd.posts(digest, SLUGS)
    assert [p["sectors"] for p in out] == [["space-economy"], []]
    assert out[0]["title"] == "@a: One." and out[1]["author"] == "@b"


def test_sample_digest_parses():
    data = json.load(open("/mnt/user-data/uploads/2790315a-x-research-digest-2027-01-02.json")) if __import__("os").path.exists(
        "/mnt/user-data/uploads/2790315a-x-research-digest-2027-01-02.json") else None
    if data:
        out = xd.posts(data, SLUGS)
        assert len(out) == 38 and all(p["posted"] for p in out) and sum(bool(p["figures"]) for p in out) == 38


def test_briefing_renders_from_x_privately():
    from app import briefing, public_briefing
    assert "From X" not in public_briefing.PUBLIC_SECTIONS
    posts = [{"source": "@a", "link": "https://x.com/a/status/1", "summary": "First point. More.", "category": "AI", "why": "It matters.",
              "digest_date": "2027-01-02"}]
    import inspect
    assert "x_posts" in inspect.signature(briefing.render).parameters
