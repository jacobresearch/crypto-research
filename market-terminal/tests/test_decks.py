from app import decks

NVDA = {"name": "NVIDIA", "note": "", "periods": "fy_minus_1",
        "metrics": {"revenue": "", "dc_hyperscale": "", "guide_revenue": "", "guide_gross_margin_non_gaap": ""}}
AMD = {"name": "AMD", "note": "", "periods": "calendar", "metrics": {"revenue": "", "data_center_revenue": ""}}
PAGES = ["Cover", "GAAP P&L $ in billions Q3 FY27 YoY % Q3 FY26 Revenue $115.8 103% $57.0",
         "Q4 FY27 Outlook Revenue $130.0 billion* + / - 3% Gross Margin % 71.0% - 72.0%"]


def test_quarters():
    assert decks.quarter_of("Q3 FY27", "fy_minus_1") == "2026-Q3"
    assert decks.quarter_of("Q4 FY 2025", "fy_minus_1") == "2024-Q4"
    assert decks.quarter_of("Q3’26", "calendar") == "2026-Q3"
    assert decks.quarter_of("Q1 2024", "calendar") == "2024-Q1"
    assert decks.quarter_of("third quarter", "calendar") is None


def test_numbers_are_matched_as_written():
    assert decks.written_in(8546, "Net Revenue $8,546 $4,341")
    assert decks.written_in(75.0, "Gross Margin % 75.0%")
    assert not decks.written_in(115.9, "Revenue $115.8")


def test_check_keeps_quoted_figures_and_drops_the_rest():
    answer = {"figures": [
        {"metric": "revenue", "period": "Q3 FY27", "value": 115.8, "unit": "usd_bn", "page": 2, "quote": "Revenue $115.8 103% $57.0"},
        {"metric": "revenue", "period": "Q3 FY26", "value": 57.0, "unit": "usd_bn", "page": 2, "quote": "Revenue $115.8 103% $57.0"},
        {"metric": "revenue", "period": "Q3 FY27", "value": 116.0, "unit": "usd_bn", "page": 2, "quote": "Revenue $115.8"},
        {"metric": "revenue", "period": "Q3 FY27", "value": 115.8, "unit": "usd_bn", "page": 3, "quote": "Revenue $115.8"},
        {"metric": "margin", "period": "Q3 FY27", "value": 1, "unit": "pct", "page": 2, "quote": "x"},
        {"metric": "guide_revenue", "period": "Q4 FY27", "value": 130.0, "low": 126.1, "high": 133.9, "unit": "usd_bn",
         "page": 3, "quote": "Revenue $130.0 billion* + / - 3%"},
        {"metric": "guide_gross_margin_non_gaap", "period": "Q4 FY27", "value": 71.5, "low": 71.0, "high": 72.0, "unit": "pct",
         "page": 3, "quote": "Gross Margin % 71.0% - 72.0%"},
    ]}
    kept, dropped = decks.check(answer, PAGES, NVDA)
    assert [(f["metric"], f["quarter"]) for f in kept] == [
        ("revenue", "2026-Q3"), ("revenue", "2025-Q3"), ("guide_revenue", "2026-Q4"), ("guide_gross_margin_non_gaap", "2026-Q4")]
    assert len(dropped) == 3


def test_own_quarter_beats_comparison_columns_and_millions_become_billions():
    meta = {"companies": {}}
    older = {"file": "AMD/q4.pdf", "sha256": "a", "quarter": "2025-Q4", "kept": 1, "dropped": [], "figures": [
        {"metric": "data_center_revenue", "period": "Q4'24", "quarter": "2024-Q4", "value": 3859, "unit": "usd_m", "page": 1, "quote": "3,859"}]}
    own = {"file": "AMD/q4-24.pdf", "sha256": "b", "quarter": "2024-Q4", "kept": 1, "dropped": [], "figures": [
        {"metric": "data_center_revenue", "period": "Q4'24", "quarter": "2024-Q4", "value": 3860, "unit": "usd_m", "page": 1, "quote": "3,860"}]}
    decks.merge(meta, "AMD", AMD, older)
    assert meta["companies"]["AMD"]["quarters"]["2024-Q4"]["data_center_revenue"]["value"] == 3.859
    decks.merge(meta, "AMD", AMD, own)
    decks.merge(meta, "AMD", AMD, older)  # reading the later deck again must not undo the deck's own figure
    slot = meta["companies"]["AMD"]["quarters"]["2024-Q4"]["data_center_revenue"]
    assert slot["value"] == 3.86 and slot["own"] and slot["file"] == "AMD/q4-24.pdf"
    assert len(meta["companies"]["AMD"]["decks"]) == 2


def test_fiscal_styles_and_other_quarter_forms():
    assert decks.quarter_of("FY27 Q1", "fy_june") == "2026-Q3"      # Microsoft, July-September 2026
    assert decks.quarter_of("Q3 FY26", "fy_june") == "2026-Q1"
    assert decks.quarter_of("FQ1-27", "fy_sept") == "2026-Q4"       # Micron, September-November 2026
    assert decks.quarter_of("Q4 FY26", "fy_sept") == "2026-Q3"
    assert decks.quarter_of("3Q26", "calendar") == "2026-Q3"        # TSMC
    assert decks.quarter_of("Q3 2026", "calendar") == "2026-Q3"


def test_powerpoint_slides_are_read_in_order(tmp_path):
    import zipfile
    path = tmp_path / "SlidesFY27q1.pptx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("ppt/slides/slide10.xml", "<a:p><a:t>Outlook</a:t></a:p>")
        z.writestr("ppt/slides/slide2.xml", "<a:p><a:t>Revenue</a:t><a:t>$92.3B</a:t></a:p><a:p><a:t>Azure &amp; cloud</a:t></a:p>")
        z.writestr("ppt/slides/slide1.xml", "<a:p><a:t>FY27 Q1</a:t></a:p>")
    assert decks.page_texts(path) == ["FY27 Q1", "Revenue $92.3B Azure & cloud", "Outlook"]


def test_quarters_written_in_words():
    assert decks.quarter_of("Fourth Quarter 2023", "calendar") == "2023-Q4"
    assert decks.quarter_of("SECOND QUARTER 2020", "calendar") == "2020-Q2"
    assert decks.quarter_of("Q2 Fiscal 2027", "fy_minus_1") == "2026-Q2"
    assert decks.quarter_of("Second Quarter of Fiscal 2027", "fy_sept") == "2027-Q1"


def test_restatements_are_kept_and_fields_recorded():
    company = {"name": "X", "note": "", "periods": "calendar", "metrics": {"revenue": "", "guide_revenue": "", "assets_on_platform": ""}}
    def deck(file, quarter, value):
        return {"file": file, "sha256": file, "quarter": quarter, "kept": 1, "dropped": [], "period_label": "Q3 2026",
                "period_end": "September 30, 2026",
                "figures": [{"metric": "revenue", "quarter": "2025-Q3", "period": "Q3'25", "value": value, "unit": "usd_bn", "page": 2, "quote": str(value)}]}
    meta = {"companies": {}}
    decks.merge(meta, "X", company, deck("X/a.pdf", "2025-Q4", 10.0))
    decks.merge(meta, "X", company, deck("X/b.pdf", "2026-Q3", 10.4))
    fig = meta["companies"]["X"]["quarters"]["2025-Q3"]["revenue"]
    assert fig["value"] == 10.4 and fig["history"][0]["value"] == 10.0 and fig["history"][0]["file"] == "X/a.pdf"
    assert (fig["kind"], fig["basis"], fig["currency"], fig["validation"], fig["period"]) == ("reported", "quarter", "USD", "quote-checked", "Q3'25")
    assert meta["companies"]["X"]["periods"]["2026-Q3"] == {"label": "Q3 2026", "ends": "September 30, 2026", "file": "X/b.pdf"}
    assert decks.basis_of("capex_ttm") == "ttm" and decks.basis_of("assets_on_platform") == "balance" and decks.kind_of("guide_revenue") == "outlook"


def test_sample_reads_the_newest_documents_and_filings(tmp_path):
    import json
    folder = tmp_path / "decks" / "X"
    folder.mkdir(parents=True)
    names = {"q1.pdf": "First Quarter 2026", "q4.pdf": "Fourth Quarter 2025", "q3.pdf": "Third Quarter 2026", "old.pdf": "Second Quarter 2023"}
    for i, (n, period) in enumerate(names.items()):
        (folder / n).write_bytes(b"%PDF " + n.encode())
    (folder / ".sources.json").write_text(json.dumps({n: {"period": p} for n, p in names.items()}))
    filings = tmp_path / "filings" / "X" / "2026-Q2"
    filings.mkdir(parents=True)
    (filings / "8-K_1_q22026exhibit991.htm").write_text("<p>Revenue was $1.0 billion.</p>")
    (filings / "8-K_1_606report.htm").write_text("<p>routing</p>")
    company = {"enabled": "sample", "filings": "exhibit99"}
    got = [p.name for p in decks.decks_for("X", tmp_path / "decks", company, tmp_path / "filings")]
    assert sorted(got) == ["8-K_1_q22026exhibit991.htm", "q1.pdf", "q3.pdf"]
    assert decks.page_texts(filings / "8-K_1_q22026exhibit991.htm") == ["Revenue was $1.0 billion."]


def test_accounting_and_templates(tmp_path):
    assert decks.accounting_of("gross_margin_non_gaap") == "non-GAAP"
    assert decks.accounting_of("free_cash_flow") == "non-GAAP"
    assert decks.accounting_of("net_income_gaap") == "GAAP"
    assert decks.accounting_of("data_center_revenue") == "GAAP"
    assert decks.accounting_of("guide_revenue") == "GAAP"
    assert decks.accounting_of("payment_volume") == "KPI"
    cfg = tmp_path / "m.yaml"
    cfg.write_text("companies:\n  V:\n    name: Visa\n    periods: fy_sept\n    template: payments\n    metrics:\n      revenue: Net revenue, Visa's definition.\n")
    loaded = decks.load_config(cfg)["V"]
    assert loaded["metrics"]["revenue"] == "Net revenue, Visa's definition."
    assert "payment_volume" in loaded["metrics"] and loaded["note"] == ""


def test_fanuc_fiscal_quarters_start_in_april():
    from app.decks import quarter_of
    assert quarter_of("Q2 FY2026", "fy_april") == "2026-Q3"
    assert quarter_of("Q4 FY2025", "fy_april") == "2026-Q1"


def test_yen_figures_stay_in_yen():
    from app.decks import to_stored, units_for
    assert units_for({"currency": "JPY"}) == ("jpy_bn", "jpy_m", "pct")
    f = {"metric": "robot_sales", "value": 98.2, "unit": "jpy_bn", "page": 26, "quote": "98.2", "file": "x.pdf", "own": True}
    s = to_stored(f)
    assert s["value"] == 98.2 and s["unit"] == "jpy_bn" and s["currency"] == "JPY"
    assert to_stored(dict(f, value=12345, unit="jpy_m"))["value"] == 12.345
    assert to_stored(dict(f, unit="usd_bn"))["currency"] == "USD"


def test_dates_as_coinbase_and_fanuc_write_them():
    assert decks.quarter_of("Q1ʼ26", "calendar") == "2026-Q1"
    assert decks.quarter_of("4th Quarter (3 months) of FY 2015", "fy_april") == "2016-Q1"
    assert decks.quarter_of("three months ended June 30, 2017", "fy_april") == "2017-Q2"
    assert decks.quarter_of("Three months ended January 26, 2025", "fy_minus_1") == "2024-Q4"
    # A six-month deck belongs to its last quarter, but its six-month figures are not that quarter's.
    assert decks.deck_quarter("Six months ended September 30, 2018", "fy_april") == "2018-Q3"
    assert decks.quarter_of("Six months ended September 30, 2018", "fy_april") is None
    assert decks.quarter_of("Q2 FY2018 (6 months)", "fy_april") is None
    assert decks.quarter_of("Q3 2026 (trailing twelve months)", "calendar") == "2026-Q3"
    assert decks.quarter_of("2026Q2", "fy_april") == "2026-Q3"
    assert decks.quarter_of("Second Quarter ended September 30, 2026", "fy_april") == "2026-Q3"
    assert decks.deck_quarter("Fourth Quarter and Full Year 2025", "calendar") == "2025-Q4"
    assert decks.deck_quarter("Not stated", "calendar") is None


def test_deck_of_pictures_is_skipped_with_a_note(tmp_path, monkeypatch, capsys):
    import zipfile
    (tmp_path / "MSFT").mkdir()
    with zipfile.ZipFile(tmp_path / "MSFT" / "a.pptx", "w") as z:
        z.writestr("ppt/slides/slide1.xml", "<p:pic/>")
    monkeypatch.setattr(decks, "ask_model", lambda *a: 1 / 0)
    decks.main(["--ticker", "MSFT", "--root", str(tmp_path), "--no-db"])  # no sys.exit
    assert "MSFT/a.pptx skipped" in capsys.readouterr().out


def test_newest_documents_by_the_month_in_their_name(tmp_path):
    for n in ("financialresult201706_e", "financialresult202609_e", "reference202609_e", "qasummary202606_e", "reference201603_e"):
        (tmp_path / f"{n}.pdf").write_text(n)
    (tmp_path / "FANUC").mkdir()
    for p in tmp_path.glob("*.pdf"):
        p.rename(tmp_path / "FANUC" / p.name)
    assert [p.stem for p in decks.decks_for("FANUC", tmp_path, {"enabled": "sample"})] == [
        "financialresult202609_e", "qasummary202606_e", "reference202609_e"]
