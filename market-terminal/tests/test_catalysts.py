from datetime import date
from unittest import mock

from app import catalysts as c

TODAY = date(2027, 1, 2)


def test_curated_dates_are_valid_and_official():
    events, problems = c.curated()
    assert not problems and len(events) >= 70
    assert all(e["url"].startswith("https://") for e in events)
    fed = [e["date"] for e in events if e["title"].startswith("Fed rate decision")]
    assert fed[0] == "2027-01-27" and len(fed) == 8
    assert any(e["date"] == "2027-01-18" and "GENIUS" in e["title"] for e in events)


def test_earnings_from_a_q4_event_list():
    payload = {"GetEventListResult": [
        {"Title": "NVIDIA Q4 FY2027 Earnings Call", "StartDate": "02/24/2027 17:00:00", "LinkToDetailPage": "/events/123"},
        {"Title": "Annual Meeting of Stockholders", "StartDate": "06/20/2027 09:00:00"},
        {"Title": "Investor Day", "StartDate": "03/01/2027 09:00:00"},
        {"Title": "Q3 results", "StartDate": "11/19/2026 17:00:00"}]}
    found = c.earnings_from_q4(payload, "NVDA", {"name": "NVIDIA", "sectors": ["ai"]}, "https://investor.nvidia.com", TODAY)
    assert [(e["date"], e["title"], e["url"]) for e in found] == [("2027-02-24", "NVIDIA results", "https://investor.nvidia.com/events/123")]


def test_sec_deadline_and_fund_name():
    text = ("...the Commission designates March 15, 2027, as the date by which the Commission shall either approve "
            "or disapprove the proposed rule change...")
    assert c.deadline_in(text) == date(2027, 3, 15)
    assert c.deadline_in("no date here") is None
    title = ("Self-Regulatory Organizations; Cboe BZX Exchange, Inc.; Notice of Designation of a Longer Period for "
             "Commission Action on a Proposed Rule Change To List and Trade Shares of the Example Sui ETF under BZX Rule 14.11(e)(4)")
    assert c.fund_in(title) == "Example Sui ETF"


def test_sec_deadlines_keep_crypto_funds_only():
    class R:
        def __init__(self, json_data=None, text=""):
            self._j, self.text, self.status_code = json_data, text, 200
        def json(self):
            return self._j
        def raise_for_status(self):
            pass
    listing = {"results": [
        {"title": "...Shares of the Example Solana Trust", "html_url": "https://www.federalregister.gov/d/1", "raw_text_url": "t1"},
        {"title": "...Shares of the Gold Miners Fund", "html_url": "https://www.federalregister.gov/d/2", "raw_text_url": "t2"}]}
    def get(url, **k):
        return R(listing) if "documents.json" in url else R(text="designates April 2, 2027, as the date by which the Commission")
    found, _ = c.sec_deadlines(TODAY, get)
    assert [(e["date"], e["title"]) for e in found] == [("2027-04-02", "SEC deadline: Example Solana Trust")]


def test_fda_meetings_from_the_federal_register():
    class R:
        status_code = 200
        def json(self):
            return {"results": [
                {"title": "Peripheral and Central Nervous System Drugs Advisory Committee; Notice of Meeting; Request for Comments",
                 "dates": "The meeting will be held on February 8, 2027, from 8:30 a.m. to 4 p.m.", "html_url": "https://www.federalregister.gov/d/a"},
                {"title": "Tobacco Products Scientific Advisory Committee; Notice of Meeting",
                 "dates": "The meeting will be held on January 21, 2027.", "html_url": "https://www.federalregister.gov/d/b"},
                {"title": "Oncologic Drugs Advisory Committee; Notice of Meeting", "dates": "held on November 3, 2026",
                 "html_url": "https://www.federalregister.gov/d/c"}]}
        def raise_for_status(self):
            pass
    found, _ = c.fda(TODAY, lambda *a, **k: R())
    assert [(e["date"], e["title"]) for e in found] == [
        ("2027-02-08", "FDA: Peripheral and Central Nervous System Drugs Advisory Committee meeting")]


def test_a_failing_source_leaves_the_rest():
    def get(*a, **k):
        raise ConnectionError("down")
    value, meta = c.build(TODAY, None, None, get=get)
    assert value >= 70 and meta["sources"]["SEC crypto ETF deadlines"].startswith("failed")
    assert not c.find_problems(meta, None)
