import os

os.environ.setdefault("DATABASE_URL", "postgresql://localhost/test")

from app.api.main import LIBRARY_KINDS, SOURCE_CATEGORIES, is_source_match, library_query  # noqa: E402


def test_news_filters_by_score_and_category():
    sql, params = library_query("ai", "news_article", 10, 30)
    assert "score" in sql and "score_category" in sql
    assert params == ["news_article", 30, 3, "ai", "ai", 10]


def test_other_kinds_filter_by_categories():
    sql, params = library_query("crypto", "podcast_episode", 5, 60)
    assert "ANY(categories)" in sql and "score" not in sql.split("WHERE")[1]
    assert params == ["podcast_episode", 60, "crypto", 5]


def test_never_selects_private_text():
    for kind in LIBRARY_KINDS:
        sql, _ = library_query("ai", kind, 5, 30)
        select = sql.split("FROM")[0].replace("categories", "").replace("metadata->>'score_category'", "")
        for private in ("text", "summary", "metadata"):
            assert private not in select


def test_source_match_uses_the_source_configs():
    assert "crypto" in SOURCE_CATEGORIES["podcast_episode"]["Bankless"]
    assert is_source_match("podcast_episode", "Bankless", "crypto", ["crypto", "ai"], None)
    assert not is_source_match("podcast_episode", "Bankless", "quantum-computing", ["quantum-computing"], None)
    assert is_source_match("news_article", "Fed", "macro", ["macro"], "macro")
    assert not is_source_match("news_article", "Fed", "ai", ["macro"], "macro")
