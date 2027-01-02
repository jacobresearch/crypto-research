from pathlib import Path
import os

from app import knowledge_base as kb


def test_new_files_read_once_in_order(tmp_path):
    (tmp_path / "ai").mkdir()
    (tmp_path / "energy").mkdir()
    a = tmp_path / "ai" / "a.pdf"; a.write_bytes(b"%PDF a")
    b = tmp_path / "ai" / "b.pdf"; b.write_bytes(b"%PDF b")
    copy = tmp_path / "energy" / "copy.pdf"; copy.write_bytes(b"%PDF a")
    e = tmp_path / "energy" / "e.pdf"; e.write_bytes(b"%PDF e")
    os.utime(b, (1, 1))
    got = [(s, p.name) for s, p, _ in kb.new_files(tmp_path, set())]
    assert got == [("ai", "b.pdf"), ("ai", "a.pdf"), ("energy", "e.pdf")]
    assert [p.name for _, p, _ in kb.new_files(tmp_path, {kb.sha256(a)})] == ["b.pdf", "e.pdf"]  # the copy of a.pdf is skipped too


def test_schema_extends_the_report_schema():
    assert {"publisher", "published", "datasets", "dashboard_ideas"} <= set(kb.SCHEMA["required"])
    assert "summary" in kb.SCHEMA["required"] and "datasets" not in kb.reports.SCHEMA["properties"]


def test_hashes_are_remembered_between_runs(tmp_path):
    from unittest import mock
    (tmp_path / "unsorted").mkdir()
    (tmp_path / "unsorted" / "Report.PDF").write_bytes(b"%PDF one")
    first = kb.new_files(tmp_path, set())
    assert [p.name for _, p, _ in first] == ["Report.PDF"]  # upper-case extensions count
    assert (tmp_path / kb.HASH_CACHE).exists()
    with mock.patch.object(kb, "sha256", side_effect=AssertionError("hashed again")):
        assert kb.new_files(tmp_path, set()) == first


def test_search_matches_every_word_and_stays_private():
    from unittest import mock
    cur = mock.MagicMock()
    cur.fetchall.return_value = []
    conn = mock.MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    assert kb.search(conn, ["stablecoin", "reserves"]) == []
    sql, params = cur.execute.call_args.args
    assert params[0] == kb.KIND and params.count("%reserves%") == 4


def test_folder_names_map_to_sectors():
    assert [kb.sector_of(n) for n in ("AI", "Space Economy", "Quantum", "Tokenisation", "Crypto", "Misc Reports")] == \
        ["ai", "space-economy", "quantum-computing", "tokenization", "crypto", "misc-reports"]


def test_topic_is_the_subfolder():
    from app import knowledge_base as kb
    assert kb.topic_of(kb.FOLDER / "AI" / "Compute, Chips & Data Centers" / "x.pdf") == "Compute, Chips & Data Centers"
    assert kb.topic_of(kb.FOLDER / "AI" / "x.pdf") is None
    assert kb.sector_of("Quantum Computing") == "quantum-computing" and kb.sector_of("Space Economy") == "space-economy"


def test_title_comes_from_the_report():
    from app import knowledge_base as kb
    assert kb.title_for(Path("1786835754974.pdf"), {"title": "Tokenized Funds 2026"}) == "Tokenized Funds 2026"
    assert kb.title_for(Path("Deep_Dive.pdf"), None) == "Deep_Dive"
