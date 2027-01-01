from datetime import date

import pytest

from app.ingestion import cloud_revenue as cr

TODAY = date(2027, 1, 1)


def amazon(values="$ 30,873 $ 33,006 $ 35,579 $ 37,587 $ 42,232 $ 45,984", stated="39",
           heads="Q2 2025 Q3 2025 Q4 2025 Q1 2026 Q2 2026 Q3 2026"):
    return (f"{heads} Y/Y % Change North America Segment: Net sales $ 1 $ 1 $ 1 $ 1 $ 1 $ 1 11 % "
            f"AWS Segment: Net sales {values} {stated} % Net sales -- Y/Y growth")


def alphabet(cloud=("15,157", "30,709"), total="127,577", day="September 30", years="2025 2026"):
    return (f"Quarter Ended {day}, {years} Revenues: Google Services $ 87,052 $ 96,302 Google Cloud {cloud[0]} {cloud[1]} "
            f"Other Bets 344 372 Hedging gains (losses) (207) 194 Total revenues $ 102,346 $ {total} "
            "Operating income (loss): Google Services $ 1 $ 2 Google Cloud 3,594 9,999")


def texts(a=None, g=None):
    return {"AMZN": [("a.htm", "https://a", a or amazon())], "GOOGL": [("g.htm", "https://g", g or alphabet())]}


def test_reads_both_tables():
    aws = cr.amazon(amazon())
    assert list(aws) == ["2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"]
    assert aws["2026-09-30"] == 45984
    assert cr.alphabet(alphabet()) == {"2025-09-30": 15157, "2026-09-30": 30709}


@pytest.mark.parametrize("read, text, message", [
    (cr.amazon, amazon(stated="29"), "Amazon states 29%"),
    (cr.amazon, amazon(heads="Q1 2025 Q3 2025 Q4 2025 Q1 2026 Q2 2026 Q3 2026"), "not consecutive"),
    (cr.amazon, "nothing here", "not found"),
    (cr.alphabet, alphabet(total="120,000"), "do not sum"),
    (cr.alphabet, alphabet(years="2024 2026"), "consecutive years"),
    (cr.alphabet, "nothing here", "not found"),
])
def test_bad_tables_are_refused(read, text, message):
    with pytest.raises(ValueError, match=message):
        read(text)


def test_recast_figure_is_a_problem():
    stored = {"companies": {"GOOGL": {"quarters": {"2025-09-30": 15000}}}}
    m = cr.build_metadata(TODAY, stored, texts())
    assert any("2025-09-30 is 15,157, but 15,000 elsewhere" in p for p in cr.find_problems(m, None, TODAY))


def test_stored_quarters_survive_missing_files():
    first = cr.build_metadata(TODAY, None, texts())
    again = cr.build_metadata(TODAY, first, {"AMZN": [], "GOOGL": []})
    assert again == first


def test_gap_and_stale_data_are_problems():
    m = cr.build_metadata(TODAY, None, texts())
    problems = cr.find_problems(m, None, TODAY)
    assert problems == ["Google Cloud has a missing quarter between 2025-09-30 and 2026-09-30"]
    assert any("AWS stops at 2026-09-30" in p for p in cr.find_problems(m, None, date(2027, 3, 1)))


def test_latest_quarter_is_one_both_have_reported():
    m = cr.build_metadata(TODAY, None, texts(g=alphabet(day="June 30")))
    assert m["latest_quarter"] == "2026-06-30"


def test_only_earnings_releases_are_read(tmp_path):
    nightly = tmp_path / "filings/GOOGL/2026-Q3"
    nightly.mkdir(parents=True)
    deck = tmp_path / "investor_decks/GOOGL"
    deck.mkdir(parents=True)
    (nightly / "8-K_0001652044-26-000080_googexhibit991q32026.htm").touch()
    (nightly / "10-Q_0001652044-26-000081_goog-20260930.htm").touch()
    (deck / "2026-06-04_d83560dex991.htm").touch()
    [found] = cr.releases("GOOGL", tmp_path)
    assert cr.release_url("GOOGL", found) == (
        "https://www.sec.gov/Archives/edgar/data/1652044/000165204426000080/googexhibit991q32026.htm")
