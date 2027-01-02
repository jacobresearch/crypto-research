def test_periods_for():
    from app.sec_decks import periods_for
    assert periods_for("1231") == "calendar"
    assert periods_for("0126") == "fy_minus_1"
    assert periods_for("0630") == "fy_june"
    assert periods_for("0927") == "fy_sept"
    assert periods_for("0331") is None


def test_classify_exhibits():
    from app.sec_decks import classify
    assert classify("coin-20261030xex991.htm") == "release"
    assert classify("q32026investorpresentation.pdf") == "presentation"
    assert classify("exhibit992.pdf") == "presentation"
    assert classify("coin-20261030.htm") is None
    assert classify("ex99-1_earningsrelease.htm") == "release"


def test_sec_route_keeps_presentation_over_release(monkeypatch, tmp_path):
    from app import deck_collector, sec_decks
    monkeypatch.setattr(sec_decks, "find", lambda t, h, y, f: [("https://x/ex991.htm", "release", "8-K filed 2026-10-30"),
                                                             ("https://x/deck.pdf", "presentation", "8-K filed 2026-10-30"),
                                                             ("https://x/ex991b.htm", "release", "8-K filed 2026-07-30")])
    found, how, _ = deck_collector.find({"sec": True}, None, 2025, "ABC", tmp_path)
    assert how == "SEC 8-K exhibits"
    assert ("https://x/deck.pdf", "", "8-K filed 2026-10-30") in found
    assert ("https://x/ex991.htm", "", "8-K filed 2026-10-30") not in found
    assert ("https://x/ex991b.htm", "", "8-K filed 2026-07-30") in found
