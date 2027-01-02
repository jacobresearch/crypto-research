def test_removed_large_token_is_not_a_failed_download():
    from app.ingestion.tokenization import find_problems, comparable_total
    stored = {"total_usd_bn": 54.3, "tokens": [{"id": "figure-heloc", "name": "Figure Heloc", "market_cap_usd_bn": 30.9},
                                              {"id": "tether-gold", "name": "Tether Gold", "market_cap_usd_bn": 2.9}]}
    new = {"total_usd_bn": 23.4, "token_count": 200, "history": {str(m): 1 for m in range(12)},
           "tokens": [{"id": "tether-gold", "name": "Tether Gold", "market_cap_usd_bn": 2.9}]}
    assert round(comparable_total(new, stored), 1) == 23.4
    assert not any("fell" in p for p in find_problems(new, stored))


def test_a_real_fall_is_still_caught():
    from app.ingestion.tokenization import find_problems
    stored = {"total_usd_bn": 54.3, "tokens": [{"id": "tether-gold", "name": "Tether Gold", "market_cap_usd_bn": 2.9}]}
    new = {"total_usd_bn": 23.4, "token_count": 200, "history": {str(m): 1 for m in range(12)},
           "tokens": [{"id": "tether-gold", "name": "Tether Gold", "market_cap_usd_bn": 2.9}]}
    assert any("fell" in p for p in find_problems(new, stored))
