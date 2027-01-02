import os

os.environ.setdefault("DATABASE_URL", "postgresql://localhost/test")

from app.api.main import LIBRARY_KINDS, SOURCE_CATEGORIES, is_source_match, library_query  # noqa: E402


def test_news_filters_by_score_and_category():
    sql, params = library_query("ai", "news_article", 10, 30)
    assert "score" in sql and "score_category" in sql
    assert params == ["news_article", 30, 3, "ai", "ai", "ai", 10]


def test_other_kinds_filter_by_categories():
    sql, params = library_query("crypto", "podcast_episode", 5, 60)
    assert "ANY(categories)" in sql and "score" not in sql.split("WHERE")[1]
    assert params == ["podcast_episode", 60, "crypto", "crypto", 5]


def test_never_selects_private_text():
    for kind in LIBRARY_KINDS:
        sql, _ = library_query("ai", kind, 5, 30)
        select = sql.split("FROM documents")[0]
        for private in (" text", "quote", "documents.summary", " summary,"):
            assert private not in select


def test_source_match_uses_the_source_configs():
    assert "crypto" in SOURCE_CATEGORIES["podcast_episode"]["Bankless"]
    assert is_source_match("podcast_episode", "Bankless", "crypto", ["crypto", "ai"], None)
    assert not is_source_match("podcast_episode", "Bankless", "quantum-computing", ["quantum-computing"], None)
    assert is_source_match("news_article", "Fed", "macro", ["macro"], "macro")
    assert not is_source_match("news_article", "Fed", "ai", ["macro"], "macro")


def test_summary_points_leave_out_quotes_and_keep_order():
    from app.api.main import summary_points

    class Cur:
        def execute(self, sql, params):
            self.sql, self.params = sql, params
        def fetchall(self):
            return [(1, "insight", "First point."), (1, "prediction", "A forecast."), (1, "insight", "Second point."),
                    (2, "data", "A figure.")]
    cur = Cur()
    points = summary_points(cur, "podcast_episode", [1, 2])
    assert "quote" not in cur.sql
    assert points == {1: ["First point.", "Second point.", "A forecast."], 2: ["A figure."]}
    assert summary_points(cur, "news_article", [1]) == {}


def test_substack_added_by_link_matches_by_its_listed_categories():
    assert is_source_match("newsletter_post", "Chipstrat", "ai", ["ai"], None, ["ai", "technology"])
    assert not is_source_match("newsletter_post", "Chipstrat", "crypto", ["crypto"], None, ["ai"])


def test_search_across_sectors_matches_every_word():
    from app.api.main import search_words
    words = search_words("NVIDIA  capex 100% a")
    assert words == ["nvidia", "capex", "100"]
    sql, params = library_query(None, "podcast_episode", 5, 90, words)
    assert "ANY(categories)" not in sql.split("EXISTS")[0].split("WHERE")[1]
    assert params.count("%nvidia%") == 3 and params[-1] == 5
    # Summary text is searched only where it may be shown, and never selected.
    assert "'claude'" in sql.split("EXISTS")[0].split("WHERE")[1]
    assert " text" not in sql.split("FROM documents")[0]


def test_news_search_keeps_the_score_floor_without_a_category():
    sql, params = library_query(None, "news_article", 5, 30, ["fed"])
    assert "score_category" not in sql.split("WHERE")[1]
    assert params[:3] == ["news_article", 30, 3] and "%fed%" in params


def test_sector_tags_decide_items_from_other_sources():
    from app.api.main import counts_for_category
    tags = {"sectors": ["ai"], "relevance": 4}
    assert counts_for_category("ai", ["macro", "technology", "ai"], tags)  # the tag, not the show's list, decides
    assert not counts_for_category("macro", ["macro", "technology", "ai"], tags)
    assert not counts_for_category("ai", [], {"sectors": ["ai"], "relevance": 2})  # tagged but not useful
    assert counts_for_category("ai", ["ai"], None) and not counts_for_category("ai", ["a", "b", "ai"], None)
