"""The terminal's Data page and the briefing show quarterly figures waiting for review."""
from contextlib import contextmanager

from app import briefing, dashboard_updates, terminal


def test_review_is_shown(monkeypatch):
    review = {"checked": "2027-02-01", "candidates": {}, "sources": [
        {"ticker": "GEV", "end": "2026-12-31", "status": "ready for review", "url": "https://example.com/a", "values": {"gas_orders_gw": 9.9}},
        {"ticker": "TSLA", "end": "2026-12-31", "status": "review required", "reason": "ValueError: <b>units</b>"},
        {"ticker": "PL", "end": "2027-01-31", "status": "period open"}]}

    @contextmanager
    def no_database():
        yield None

    monkeypatch.setattr(terminal, "db", no_database)
    monkeypatch.setattr("app.ingestion.agentic.latest_metadata", lambda conn, name: None)
    monkeypatch.setattr(dashboard_updates, "latest_review", lambda: review)
    page = terminal.data_operations().body.decode()
    assert "gas_orders_gw" in page and 'href="https://example.com/a"' in page and "period open" in page
    assert "&lt;b&gt;units" in page and "<b>units" not in page
    assert briefing.quarterly_ready() == ["GEV"]
    monkeypatch.setattr(dashboard_updates, "latest_review", lambda: None)
    assert "No check has run yet" in terminal.data_operations().body.decode()
    assert briefing.quarterly_ready() == []
