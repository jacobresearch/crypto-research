from datetime import date

from app.ingestion import physical_ai_adoption as p


def test_config_is_clean_and_stored():
    value, m = p.build(date(2027, 1, 1), None, None)
    assert m["problems"] == []
    assert m["series"]["robot_installations"]["China"]["2025"]["value"] == 354000
    assert m["series"]["robot_installations"]["World"]["2026"]["kind"] == "forecast"
    assert value == 5000000


def test_bad_figures_are_caught():
    bad = [{"series": "robot_installations", "region": "World", "period": "2025", "value": 1, "kind": "forecast",
            "class": "A", "source": "x", "url": "http://x", "published": "2026"},
           {"series": "nope", "region": "World", "period": "25", "value": 1, "kind": "reported", "class": "A",
            "source": "x", "url": "https://x", "published": "2026"}]
    found = " ".join(p.problems_in(bad))
    assert "forecast must be class F" in found and "https" in found and "unknown series" in found and "YYYY" in found


def test_deployment_series_are_stored():
    _, m = p.build(date(2027, 1, 1), None, None)
    assert m["series"]["robot_installations"]["World"]["2025"]["value"] == 603307
    assert m["series"]["robotaxi_weekly_rides"]["Waymo"]["2026-12"]["approximate"] is True
    assert m["series"]["humanoid_shipments"]["World"]["2026"]["kind"] == "forecast"
    assert m["series"]["humanoid_shipments_ytd"]["World"]["2026-09"]["class"] == "C"
