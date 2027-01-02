from datetime import date
from unittest import mock

import pytest
import requests

from app.ingestion import bitcoin_network as bn

STORED = {"as_of": "2027-01-01", "adjustments": [{"date": "2026-12-20", "difficulty_t": 150.0}], "adjustment_count": 520,
          "latest_adjustment": {"date": "2026-12-20", "difficulty_t": 150.0}, "difficulty_month_end_t": {"2026-12": 150.0},
          "difficulty_year_start_t": {"2026": 110.0}, "btc_price_year_start": {str(y): 1.0 for y in range(2020, 2028)}}


def fake_get(url, params=None, **kwargs):
    if "mempool" in url:
        raise requests.ConnectionError("Network is unreachable")
    if "blockchain" in url:
        return {"values": [{"x": 1798761600 + i * 86400, "y": 10.0} for i in range(800)]}
    return {"coins": {"coingecko:bitcoin": {"price": 50000.0, "timestamp": 1798761600}}}


def test_keeps_last_difficulty_when_mempool_is_unreachable():
    with mock.patch.object(bn, "get_json", side_effect=fake_get):
        value, m = bn.build(date(2027, 1, 2), STORED, None)
    assert value == 150.0 and m["adjustment_count"] == 520
    assert m["difficulty_as_of"] == "2027-01-01" and m["as_of"] == "2027-01-02"
    assert m["btc_price_now"]["usd"] == 50000.0
    assert bn.find_problems(m, STORED) == []


def test_fails_when_there_is_nothing_to_keep():
    with mock.patch.object(bn, "get_json", side_effect=fake_get), pytest.raises(requests.ConnectionError):
        bn.build(date(2027, 1, 2), None, None)
