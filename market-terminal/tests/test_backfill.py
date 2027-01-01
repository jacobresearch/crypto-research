from datetime import datetime, timezone
from unittest import mock

import pytest

from app import backfill, newsletters
from app.podcasts import ClaudeUnavailable


class FakeResponse:
    def __init__(self, body, status=200, ctype="application/json"):
        self.body, self.status_code, self.headers = body, status, {"content-type": ctype}

    def json(self):
        return self.body


ARCHIVE = [
    {"title": "Free new", "slug": "free-new", "audience": "everyone", "post_date": "2026-12-20T10:00:00.000Z",
     "canonical_url": "https://x.substack.com/p/free-new"},
    {"title": "Paid", "slug": "paid", "audience": "only_paid", "post_date": "2026-12-10T10:00:00.000Z",
     "canonical_url": "https://x.substack.com/p/paid"},
    {"title": "Too old", "slug": "old", "audience": "everyone", "post_date": "2026-08-01T10:00:00.000Z",
     "canonical_url": "https://x.substack.com/p/old"},
]


def fake_get(url, params=None, **kwargs):
    if url.endswith("/api/v1/archive"):
        return FakeResponse(ARCHIVE if params["offset"] == 0 else [])
    assert url.endswith("/api/v1/posts/free-new"), "only free posts are opened"
    return FakeResponse({"body_html": "<p>" + "word " * 400 + "</p>"})


def test_archive_takes_free_posts_since_the_date_only():
    letter = {"name": "X", "feed": "https://x.substack.com/feed", "categories": ["ai"]}
    posts = newsletters.archive_posts(letter, datetime(2026, 10, 3, tzinfo=timezone.utc), get=fake_get, pause=0)
    assert [p["title"] for p in posts] == ["Free new"]
    assert posts[0]["words"] == 400 and not posts[0]["preview_only"]


def test_archive_ignores_sites_without_a_feed_path():
    assert newsletters.archive_posts({"name": "Y", "feed": "https://example.com/rss.xml"}, datetime.now(timezone.utc)) == []
    assert newsletters.archive_base({"feed": "https://www.netinterest.co/feed"}) == "https://www.netinterest.co"


def test_models_out_is_told_apart_from_a_bad_item():
    assert backfill.models_out(ClaudeUnavailable("limit"))
    assert backfill.models_out(RuntimeError("Claude Code failed (limit); Codex failed (cap)"))
    assert not backfill.models_out(RuntimeError("no PDF found on the report's page"))


def test_out_of_models_stops_without_marking_the_item_failed():
    conn = mock.Mock()
    items = [{"id": 1, "source": "S", "title": "A"}, {"id": 2, "source": "S", "title": "B"}]
    with mock.patch("app.podcasts.record_failure") as record:
        with pytest.raises(backfill.OutOfModels):
            backfill.work_through(conn, "report", items, mock.Mock(side_effect=ClaudeUnavailable("limit")), 1e12)
        record.assert_not_called()
        done, failed = backfill.work_through(conn, "report", items, mock.Mock(side_effect=RuntimeError("bad pdf")), 1e12)
        assert (done, failed) == (0, 2) and record.call_count == 2


def test_regular_queues_leave_backfill_items_alone():
    from app import documents, podcasts, reports
    cur = mock.MagicMock()
    cur.description = []
    conn = mock.MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    podcasts.waiting(conn, 5)
    sql, params = cur.execute.call_args.args
    assert documents.IS_BACKFILL in sql and params[2] is False
    reports.relevant_waiting(conn, 5, backfill=True)
    sql, params = cur.execute.call_args.args
    assert documents.IS_BACKFILL in sql and params[3] is True


def test_archive_skips_posts_stored_on_an_earlier_night():
    letter = {"name": "X", "feed": "https://x.substack.com/feed"}
    known = frozenset({"https://x.substack.com/p/free-new"})

    def no_post_fetch(url, params=None, **kwargs):
        assert url.endswith("/api/v1/archive"), "a stored post is not opened again"
        return FakeResponse(ARCHIVE if params["offset"] == 0 else [])
    assert newsletters.archive_posts(letter, datetime(2026, 10, 3, tzinfo=timezone.utc), get=no_post_fetch,
                                     known=known, pause=0) == []
