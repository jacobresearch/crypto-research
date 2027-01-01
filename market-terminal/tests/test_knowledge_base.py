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
