"""Reconcile the public snapshot against the original private exhibit archive."""
import json
import os
import re
from pathlib import Path

import pytest

from app import decks


ROOT = Path(os.environ.get("QUANTUM_FILINGS_DIR", decks.FILINGS_DIR))
DATA = Path(__file__).resolve().parents[2] / "website/lib/quantum"
HISTORY = json.loads((DATA / "history.json").read_text())


def test_archive():
    quarters = [f"{year}-Q{quarter}" for year in range(2023, 2027)
                for quarter in range(1, 5) if (year, quarter) <= (2026, 3)]
    assert set(HISTORY) == {"IONQ", "QBTS", "RGTI", "QUBT"}
    files = set()
    for ticker, records in HISTORY.items():
        assert list(records) == (quarters[-5:] if ticker == "QUBT" else quarters)
        for row in records.values():
            assert row["file"] not in files
            assert re.fullmatch(ticker + r"/8-K_\d{10}-\d{2}-\d{6}_[\w.-]+\.htm", row["file"])
            files.add(row["file"])
            assert row["revenue"] > 0
    assert HISTORY["QBTS"]["2026-Q3"]["bookings"] == 0.0019
    assert HISTORY["IONQ"]["2026-Q3"]["revenue"] == 0.173831


def test_thousands_only_when_opted_in():
    assert "usd_k" not in decks.units_for({})
    assert "usd_k" not in decks.units_for(dict(currency="EUR", allow_thousands=True))
    company = decks.load_config()["QBTS"]
    assert "usd_k" in decks.units_for(company)
    sample = dict(value=4513, metric="revenue", period="Q3 2026", unit="usd_k", page=1,
                  quote="Revenue $ 4,513", file="example.htm", own=True)
    assert decks.to_stored(sample)["value"] == 0.004513
    assert not decks.check({"figures": [sample]}, ["Revenue $ 3,739"], company)[0]


def reconcile(ticker, q, row):
    path = ROOT / ticker / q / Path(row["file"]).name
    company = decks.load_config()[ticker]
    period = q[-2:] + " " + q[:4]
    pages = decks.page_texts(path)
    figures = []

    def add(metric, pattern, unit):
        for i, page in enumerate(pages, 1):
            m = re.search(pattern, page, re.I)
            if m:
                figures.append(dict(metric=metric, period=period, page=i, quote=m[0],
                                    value=float(m[1].replace(",", "")), unit=unit))
                return
        raise AssertionError((ticker, q, metric))

    # The first value in the current three-month column, never the YTD total.
    text = re.sub(r"\s+", " ", " ".join(pages).replace("\u200b", ""))
    revenue = re.search(r"(?:Total )?[Rr]evenues? \$ ([0-9,]+) ", text)
    assert revenue, path
    header = text[max(revenue.start()-360, 0):revenue.start()].lower()
    month = ["march", "june", "september", "december"][int(q[-1])-1]
    assert all(k in header for k in ("three months", "thousands", q[:4], month)), path
    add("revenue", r"Revenue[\s\u200b]+\$ ([\d,]+)\b", "usd_k")
    assert figures[0]["value"] == int(revenue[1].replace(",", ""))
    if ticker == "QBTS" and q >= "2025-Q1":
        add("bookings", r"(?:Bookings for the (?:first|second|third) quarter of (?:fiscal )?20\d\d were|"
            r"Closed Bookings of|Bookings 1 : Bookings were) \$([\d.]+) million", "usd_m")
    if ticker == "QBTS" and q >= "2026-Q1":
        add("rpo", r"(?:unsatisfied related to customer contracts totaled|Remaining Performance Obligations of) "
            r"\$([\d.]+) million", "usd_m")
    if ticker == "IONQ" and q == "2026-Q3":
        add("rpo", r"Remaining Performance Obligations more than doubled to \$([\d.]+) billion", "usd_bn")
    if ticker == "QUBT" and q >= "2026-Q1":
        add("backlog", r"contract backlog (?:was|totaled) approximately \$([\d.]+) million", "usd_m")

    deck = decks.process_deck(path, ticker, company, dict(deck_period=period, figures=figures))
    assert not deck["dropped"]
    result = decks.merge({}, ticker, company, deck)["companies"][ticker]["quarters"][q]
    assert row == dict(file=deck["file"], **{k: v["value"] for k, v in result.items()})


def need_archive(ticker):
    if "QUANTUM_FILINGS_DIR" not in os.environ and not (ROOT / ticker).is_dir():
        pytest.skip("Private SEC archive not installed")


def release(ticker, q):
    return ROOT / ticker / q / Path(HISTORY[ticker][q]["file"]).name


@pytest.mark.parametrize("ticker, q", [(ticker, q) for ticker in HISTORY for q in HISTORY[ticker]])
def test_local_releases(ticker, q):
    """The filings job keeps about two years, so older releases may not be on this machine."""
    need_archive(ticker)
    if not release(ticker, q).is_file():
        pytest.skip(f"{ticker} {q} release not in the archive: {release(ticker, q).name}")
    reconcile(ticker, q, HISTORY[ticker][q])


@pytest.mark.parametrize("ticker", list(HISTORY))
def test_some_release_can_be_checked(ticker):
    need_archive(ticker)
    assert any(release(ticker, q).is_file() for q in HISTORY[ticker]), f"no {ticker} release could be checked"


def test_production_share():
    if "QUANTUM_FILINGS_DIR" not in os.environ and not (ROOT / "QBTS").is_dir():
        pytest.skip("Private SEC archive not installed")
    # The investor slide lists the percentages in reverse order in extracted
    # text. Establish the period from the accompanying earnings release.
    data = json.loads((DATA / "production.json").read_text())
    directory = ROOT / "QBTS/2026-Q2"
    deck = " ".join(decks.page_texts(directory / Path(data["file"]).name))
    release = " ".join(decks.page_texts(directory / Path(HISTORY["QBTS"]["2026-Q2"]["file"]).name))
    assert "QCaaS Production Revenue as a % of Total QCaaS Revenue" in deck
    for period in data["periods"]:
        year = period["half"].split()[1]
        pct = str(period["share_pct"]) + "%"
        assert pct in deck
        assert f"${period['revenue_usd_m']} million, or {pct} of total QCaaS revenue, for the first half of {year}" in release
