from app import sec_facts as sf


def fact(start, end, val, form="10-Q", filed="2026-11-20", accn="a"):
    return {"start": start, "end": end, "val": val, "form": form, "filed": filed, "accn": accn}


# An NVIDIA-like fiscal year: ends late January; quarters end late April, July, October.
DATA = {"entityName": "Example", "facts": {"us-gaap": {
    "Revenues": {"units": {"USD": [
        fact("2025-01-27", "2025-04-27", 44e9, filed="2025-05-28"),
        fact("2025-04-28", "2025-07-27", 46e9, filed="2025-08-27"),
        fact("2025-01-27", "2025-07-27", 90e9, filed="2025-08-27"),
        fact("2025-07-28", "2025-10-26", 57e9, filed="2025-11-19"),
        fact("2025-01-27", "2025-10-26", 147e9, filed="2025-11-19"),
        fact("2025-01-27", "2026-01-25", 215e9, form="10-K", filed="2026-02-25"),
        # A later filing restates Q2.
        fact("2025-04-28", "2025-07-27", 46.5e9, filed="2026-08-26", accn="b"),
    ]}},
    "NetCashProvidedByUsedInOperatingActivities": {"units": {"USD": [
        fact("2025-01-27", "2025-04-27", 27e9),
        fact("2025-01-27", "2025-07-27", 42e9),
        fact("2025-01-27", "2025-10-26", 66e9),
    ]}},
    "Assets": {"units": {"USD": [fact(None, "2025-10-26", 160e9)]}},
}}}


def test_calendar_quarters_follow_the_nearest_quarter_end():
    assert sf.calendar_quarter("2026-10-26") == "2026-Q3"   # NVIDIA
    assert sf.calendar_quarter("2026-11-27") == "2026-Q4"   # Micron
    assert sf.calendar_quarter("2026-01-25") == "2025-Q4"
    assert sf.calendar_quarter("2026-09-30") == "2026-Q3"


def test_quarters_reported_calculated_and_restated():
    q = sf.company_financials(DATA)
    assert q["2025-Q3"]["revenue"]["value"] == 57 and q["2025-Q3"]["revenue"]["kind"] == "reported"
    q4 = q["2025-Q4"]["revenue"]
    assert q4["value"] == 68 and q4["kind"] == "calculated" and "less" in q4["formula"]
    q2 = q["2025-Q2"]["revenue"]
    assert q2["value"] == 46.5 and q2["history"] == [{"value": 46.0, "accn": "a", "filed": "2025-08-27"}]
    assert q["2025-Q2"]["operating_cash_flow"]["value"] == 15 and q["2025-Q2"]["operating_cash_flow"]["kind"] == "calculated"
    assert q["2025-Q3"]["operating_cash_flow"]["value"] == 24
    assert q["2025-Q1"]["operating_cash_flow"]["kind"] == "reported"
    assert q["2025-Q3"]["total_assets"]["value"] == 160


def test_reconcile_lists_matches_and_differences():
    sec = {"NVDA": {"quarters": sf.company_financials(DATA)}}
    decks = {"companies": {"NVDA": {"quarters": {
        "2025-Q3": {"revenue": {"value": 57.0, "unit": "usd_bn", "file": "NVDA/x.pdf"}},
        "2025-Q1": {"revenue": {"value": 45.0, "unit": "usd_bn", "file": "NVDA/y.pdf"}},
        "2025-Q2": {"gross_margin_gaap": {"value": 72.0, "unit": "pct"}},
    }}}}
    r = sf.reconcile(sec, decks)["NVDA"]
    assert r["matched"] == 1
    assert r["differences"] == [{"quarter": "2025-Q1", "metric": "revenue", "deck": 45.0, "sec": 44.0,
                                 "deck_file": "NVDA/y.pdf", "sec_accn": "a", "sec_kind": "reported"}]
