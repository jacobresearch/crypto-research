from app import depin_disclosures as dd

INDEX = b"""<?xml version="1.0"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<sitemap><loc>https://x.io/sitemap-pages.xml</loc></sitemap></sitemapindex>"""
PAGES = b"""<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://x.io/blog/update-march</loc><lastmod>2026-04-02T10:00:00Z</lastmod></url>
<url><loc>https://x.io/blog/page/2</loc></url><url><loc>https://x.io/blog</loc></url>
<url><loc>https://x.io/jp/blog/update-march</loc></url></urlset>"""


def test_sitemap_index_is_followed_and_filtered():
    entries = dd.sitemap_entries(INDEX, lambda url: PAGES)
    assert ("https://x.io/blog/update-march", "2026-04-02") in entries
    project = {"include": ["/blog/"], "exclude": ["/blog/page/", "/jp/"]}
    assert [u for u, _ in entries if dd.wanted(u, project)] == ["https://x.io/blog/update-march"]


def test_read_post_takes_date_title_and_text():
    html = """<html><head><title>March update</title>
    <script type="application/ld+json">{"datePublished": "2026-04-01T09:00:00Z"}</script></head>
    <body><nav><a>Home</a></nav><article><h1>March update</h1><p>We now have over 270K registered drivers.</p>
    <p>They mapped 251M km.</p></article><footer>© NATIX</footer></body></html>"""
    post = dd.read_post(html)
    assert post["published"] == "2026-04-01" and post["date_source"] == "json-ld"
    assert "270K registered drivers" in post["text"] and "Home" not in post["text"] and "NATIX" not in post["text"]


def test_scaled_values_are_recognised():
    assert dd.stated(270000, "We now have over 270K registered drivers.")
    assert dd.stated(251_000_000, "They mapped 251M km.")
    assert dd.stated(7_300_000, "annualised revenue of $7.3 million")
    assert dd.stated(22000, "more than 22,000 stations")
    assert not dd.stated(1_000_000, "over 270K drivers")


def test_check_keeps_only_quoted_figures_and_classes_targets_f():
    project = {"name": "NATIX", "metrics": {"registered_drivers": "", "km_mapped": ""}}
    text = "We now have over 270K registered drivers. They mapped 251M km. We aim for 1 billion km by 2027."
    answer = {"figures": [
        {"metric": "registered_drivers", "value": 270000, "unit": "count", "kind": "point_in_time", "approximate": True,
         "as_of": None, "period": "", "quote": "We now have over 270K registered drivers."},
        {"metric": "km_mapped", "value": 1e9, "unit": "km", "kind": "target", "approximate": False,
         "as_of": None, "period": "by 2027", "quote": "We aim for 1 billion km by 2027."},
        {"metric": "km_mapped", "value": 300e6, "unit": "km", "kind": "cumulative", "approximate": False,
         "as_of": None, "period": "", "quote": "They mapped 251M km."},
        {"metric": "revenue_usd", "value": 5, "unit": "usd", "kind": "period", "approximate": False,
         "as_of": None, "period": "", "quote": "They mapped 251M km."}]}
    kept, dropped = dd.check(answer, text, project)
    assert [f["value"] for f in kept] == [270000, 1e9]
    assert [dd.confidence(f) for f in kept] == ["C", "F"]
    assert len(dropped) == 2


def test_merge_keeps_history_by_date():
    meta = {}
    project = {"name": "NATIX", "metrics": {"registered_drivers": "Registered drivers."}}
    fig = {"metric": "registered_drivers", "value": 270000, "unit": "count", "kind": "point_in_time", "approximate": True,
           "as_of": "2026-03", "period": "", "quote": "over 270K registered drivers"}
    dd.merge(meta, "NATIX", project, {"url": "u2", "title": "March", "published": "2026-04-01", "date_source": "meta"}, [fig], [])
    dd.merge(meta, "NATIX", project, {"url": "u1", "title": "Jan", "published": "2026-02-01", "date_source": "meta"},
             [dict(fig, value=200000, as_of="2026-01", quote="200K registered drivers")], [])
    rows = meta["projects"]["NATIX"]["metrics"]["registered_drivers"]
    assert [r["value"] for r in rows] == [200000, 270000] and rows[1]["confidence"] == "C"


def test_humanoid_set_uses_its_own_config_archive_and_signal():
    from app import depin_disclosures as d
    h = d.SETS["humanoids"]
    config = d.load_config(h["config"])
    assert {"FIGURE", "AGLT", "BOSTON"} <= set(config["projects"])
    assert "units_deployed" in config["projects"]["AGLT"]["metrics"]
    assert h["signal"] == "humanoid_disclosures" and h["archive"].name == "humanoid_disclosures"
    assert "humanoid robot company" in d.SYSTEM.format(subject=h["subject"])
    assert d.wanted("https://www.agilityrobotics.com/content/agility-unveils-digit-5", config["projects"]["AGLT"])
    assert not d.wanted("https://www.agilityrobotics.com/careers", config["projects"]["AGLT"])
