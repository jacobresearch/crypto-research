"""Reconcile the fintech chart archive against the same local releases as app.decks."""
import json
import re
from pathlib import Path

import pytest

from app import decks

HISTORY = json.loads((Path(__file__).resolve().parents[2] / "website/lib/fintech/history.json").read_text())


def test_revenue_and_quarter_alignment():
    assert list(HISTORY["HOOD"]) == list(HISTORY["SCHW"])
    for q, row in HISTORY["HOOD"].items():
        assert sum(row[k] for k in ("transaction_revenue", "net_interest_revenue", "other_revenue")) == pytest.approx(row["revenue"])
        assert ("total_platform_assets" in row) == (q >= "2025-Q1")


# First occurrence of the standalone three-month table, current-period column.
def verify(ticker, q, row):
    company = decks.load_config()[ticker]
    path = decks.FILINGS_DIR / ticker / q / Path(row["file"]).name
    assert path.exists(), path
    pages = decks.page_texts(path)
    period = q[-2:] + " " + q[:4]
    figures = []

    def add(key, pattern, unit="usd_bn"):
        for i, text in enumerate(pages, 1):
            match = re.search(pattern, text)
            if match:
                figures.append(dict(metric=key, page=i, period=period, quote=match[0],
                                    value=float(match[1].replace(",", "")), unit=unit))
                return
        raise AssertionError((ticker, q, key))

    if ticker == "HOOD":
        add("net_deposits", r"Net Deposits were \$([0-9.]+) billion, an annualized")
        if q >= "2025-Q1":
            add("total_platform_assets", r"Total Platform Assets [^•]{0,58}?to \$([0-9.]+) billion")
        for key, label in [("transaction_revenue", "Transaction-based revenues"),
                           ("net_interest_revenue", "Net interest revenues"),
                           ("other_revenue", "Other revenues"), ("revenue", "Total net revenues")]:
            add(key, label + r" (?:\$ )?[\d,]+ (?:\$ )?([\d,]+) [\d()]+ % [\d$]", "usd_m")
    else:
        add("net_new_assets", r"Total net new assets [^$]{1,20}\$ ([\d,.]+)")
        add("total_client_assets", r"Total client assets [^$]{1,20}\$ ([\d,.]+)")
    deck = decks.process_deck(path, ticker, company, dict(deck_period=period, figures=figures))
    assert not deck["dropped"]
    merged = decks.merge({}, ticker, company, deck)["companies"][ticker]["quarters"][q]
    assert row == dict(file=deck["file"], **{k: v["value"] for k, v in merged.items()})


@pytest.mark.parametrize("ticker", ["HOOD", "SCHW"])
def test_local_earnings_releases(ticker):
    if not (decks.FILINGS_DIR / ticker).is_dir():
        pytest.skip("Private SEC archive not installed")
    for q, row in HISTORY[ticker].items():
        verify(ticker, q, row)
