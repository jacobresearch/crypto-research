import copy


def good_analysis():
    from app.company_writer import ANALYSIS_FORMAT
    d = copy.deepcopy(ANALYSIS_FORMAT)
    d.update(ticker="RIOT", stats=d["stats"] * 3,
             sources=[{"label": f"s{i}", "href": f"https://example.com/{i}"} for i in range(3)])
    return d


def test_good_analysis_passes():
    from app.company_writer import check_analysis
    assert check_analysis(good_analysis(), "RIOT") == []


def test_banned_words_and_missing_sections_are_caught():
    from app.company_writer import check_analysis
    d = good_analysis()
    d["summary"] += " Our price target implies upside; the stock looks undervalued."
    d["sections"] = [s for s in d["sections"] if s["id"] != "bear-thesis"]
    problems = check_analysis(d, "RIOT")
    assert "missing section bear-thesis" in problems
    assert any("price target" in p for p in problems) and any("undervalued" in p for p in problems)


def test_sector_check():
    from app.company_writer import check_sector
    d = {"market": {"figures": [{"url": "https://a"}, {"url": "https://b"}]},
         "companies": [{"name": f"C{i}", "url": "https://c", "sources": []} for i in range(12)]}
    assert check_sector(d, "robotics") == []
    d["companies"] = d["companies"][:3]
    assert "only 3 companies" in check_sector(d, "robotics")
