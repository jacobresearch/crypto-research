from app import data_ops


def test_quarter_range():
    assert data_ops.quarter_range("2025-Q3", "2026-Q1") == ["2025-Q3", "2025-Q4", "2026-Q1"]


def test_coverage_and_queue():
    decks = {"companies": {"NVDA": {
        "quarters": {"2023-Q1": {"revenue": {"value": 7.2, "file": "NVDA/a.pdf"}},
                     "2023-Q3": {"revenue": {"value": 18.1, "file": "NVDA/c.pdf",
                                             "history": [{"value": 18.0, "file": "NVDA/b.pdf"}]}}},
        "decks": [{"file": "NVDA/c.pdf", "quarter": "2023-Q3", "dropped": ["margin Q3: quote not on page 4"]}]}},
        "last_run_failures": ["AMD/x.pdf: deck period 'Third Quarter' not understood"]}
    sec = {"companies": {"NVDA": {"quarters": {"2023-Q1": {}, "2023-Q2": {}, "2023-Q3": {}}}},
           "reconciliation": {"NVDA": {"matched": 2, "differences": [
               {"quarter": "2023-Q1", "metric": "revenue", "deck": 7.2, "sec": 7.19, "deck_file": "NVDA/a.pdf", "sec_kind": "reported"}]}}}
    config = {"NVDA": {"name": "NVIDIA"}, "MSFT": {"name": "Microsoft", "enabled": "sample"}, "MU": {"name": "Micron", "enabled": False}}
    view = data_ops.build(decks, sec, config)
    nvda = view["companies"][0]
    assert (nvda["status"], nvda["deck_quarters"], nvda["sec_quarters"], nvda["missing_deck"], nvda["missing_sec"]) == \
        ("extracting", 2, 3, ["2023-Q2"], [])
    assert [c["status"] for c in view["companies"]] == ["extracting", "sampling", "off"]
    assert [e["type"] for e in view["exceptions"]] == ["SEC difference", "Unreadable document", "Restated", "Dropped figures"]
