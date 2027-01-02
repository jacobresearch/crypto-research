from datetime import date


def test_pace_and_finish_date():
    from app.backfill import pace
    p = pace(done_recent=70, added_recent=14, waiting=90, today=date(2027, 1, 2))
    assert p["per_day"] == 10.0 and p["net_per_day"] == 8.0
    assert p["eta"] == date(2027, 1, 14)  # 90 / 8 = 11.25 -> 12 days


def test_pace_when_not_shrinking_or_done():
    from app.backfill import pace
    assert pace(7, 7, 50, date(2027, 1, 2))["note"] == "not shrinking at the current pace"
    assert pace(0, 0, 50, date(2027, 1, 2))["note"] == "no progress this week"
    assert pace(5, 0, 0, date(2027, 1, 2))["note"] == "done"


def test_backfill_html_summary():
    from app.terminal import backfill_html
    rows = [{"name": "Podcast episodes", "summarised": 120, "last_day": 9, "last_week": 56, "per_day": 8.0, "added_week": 7,
             "waiting": 140, "failed": 2, "reached": None, "eta": date(2027, 1, 23), "note": ""},
            {"name": "House views", "summarised": 40, "last_day": 15, "last_week": 70, "per_day": 10.0, "added_week": 14,
             "waiting": 90, "failed": 0, "reached": None, "eta": date(2027, 1, 14), "note": ""}]
    out = backfill_html(rows)
    assert "230 items waiting." in out
    assert "finishes around 23 January 2027" in out
    assert "<td>140</td>" in out
