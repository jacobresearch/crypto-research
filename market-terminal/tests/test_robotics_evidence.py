from datetime import date

from app.ingestion import robotics_evidence as r


def test_config_is_clean_and_sorted():
    value, m = r.build(date(2027, 1, 1), None, None)
    assert m["problems"] == []
    assert value == len(m["results"]) > 0
    amounts = [x["amount_usd"] for x in m["rounds"]]
    assert amounts == sorted(amounts, reverse=True)
    dates = [x["date"] for x in m["results"]]
    assert dates == sorted(dates, reverse=True)
    assert {x["tested_by"] for x in m["results"]} <= set(r.TESTED_BY)


def test_bad_items_are_caught():
    bad = {
        "results": [{"system": "X", "developer": "Y", "tested_by": "friend", "tester": "Z", "date": "2026",
                     "test": "t", "what": "w", "result": "r", "value": 5, "source": "s", "url": "http://x"}],
        "rounds": [{"company": "A", "amount_usd": 10, "valuation_usd": 5, "round": "B", "date": "2026-01-01",
                    "what": "w", "source": "s", "url": "https://x"}],
        "exits": [{"company": "C", "kind": "merger", "venue": "v", "amount": "a", "date": "2026-01-01",
                   "what": "w", "source": "s", "url": "https://x"}],
    }
    found = " ".join(r.problems_in(bad))
    for text in ("tested_by", "YYYY-MM-DD", "https", "value and unit", "valuation is smaller", "kind must be"):
        assert text in found
