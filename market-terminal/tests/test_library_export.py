import json
from datetime import datetime, timezone


class FakeCursor:
    def __init__(self):
        self.step = 0
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False
    def execute(self, sql, params=None):
        self.step += 1
    def fetchall(self):
        if self.step == 1:
            return [(7, "house_view", "ING Think", "Hydrogen: 3 calls", "https://think.ing.com/h",
                     datetime(2027, 1, 2, tzinfo=timezone.utc), ["energy"], "Projects advance, markets lag.", {"sectors": ["energy"], "relevance": 4})]
        return [(7, "finding", "Data centres compete for power.", "compete with electrolysers", "p. 2")]


class FakeConn:
    def cursor(self):
        return FakeCursor()


def test_export_writes_summaries_and_search_finds_them(tmp_path, capsys, monkeypatch):
    from app import library_export
    import app.ingestion.agentic as agentic
    monkeypatch.setattr(agentic, "latest_metadata", lambda conn, s: {"companies": {}})
    meta = library_export.export(FakeConn(), tmp_path)
    assert meta["counts"] == {"house_view": 1}
    line = json.loads((tmp_path / "library.jsonl").read_text().splitlines()[0])
    assert line["items"][0]["text"] == "Data centres compete for power." and line["published"] == "2027-01-02"
    import runpy, sys
    monkeypatch.setattr(sys, "argv", ["x", str(tmp_path / "library.jsonl"), "power", "--kind", "house_view", "--sector", "energy"])
    runpy.run_path(str(library_export.ROOT.parent / "scripts/library_search.py"), run_name="__main__")
    out = capsys.readouterr().out
    assert "ING Think: Hydrogen: 3 calls [energy; relevance 4]" in out and "1 matches" in out
