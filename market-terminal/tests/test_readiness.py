def test_summary():
    from app.readiness import check, summary
    assert summary([check("News", "ok", "x")]) == "Everything is ready."
    assert summary([check("News", "fail", "x"), check("Audio", "warn", "y")]) == "Not ready: News."
    assert summary([check("Audio", "warn", "y")]) == "Ready, with things to look at: Audio."
