from app import dataset_changes as dc


def construction(months):
    return {"months": {m: {"data_centers": v, "general_office": 1, "manufacturing": 1, "nonresidential": 10}
                       for m, v in months.items()}}


def snap(meta):
    facts, unreadable = dc.snapshot_from(meta)
    assert unreadable == []
    return facts


def stored(facts):
    return {k: dc.stored(f) for k, f in facts.items()}


def test_first_run_reports_nothing():
    facts = snap({"us_data_center_construction": construction({"2026-08": 90, "2026-09": 95, "2026-10": 100})})
    assert dc.changes({}, facts) == []


def test_new_month_with_record_is_notable():
    before = snap({"us_data_center_construction": construction({"2026-07": 80, "2026-08": 90, "2026-09": 95})})
    after = snap({"us_data_center_construction": construction({"2026-07": 80, "2026-08": 90, "2026-09": 95, "2026-10": 105.2})})
    [change] = dc.changes(stored(before), after)
    assert "$105.2B for Oct 2026" in change["text"] and "$95.0B for Sep 2026" in change["text"]
    assert "+10.7%" in change["text"]
    assert change["notable"] == ["the highest of the 4 months on record"]
    assert change["href"].endswith("/dashboards/ai/data-centres#us-data-centre-construction-spending")


def test_small_daily_move_is_not_reported_but_a_big_one_is():
    def tokenized(total, day):
        return {"tokenized_assets": {"total_usd_bn": total, "as_of": day, "daily_totals": {}}}
    before = stored(snap(tokenized(50.0, "2026-12-31")))
    assert dc.changes(before, snap(tokenized(50.5, "2027-01-01"))) == []
    [change] = dc.changes(before, snap(tokenized(53.0, "2027-01-01")))
    assert "+6.0%" in change["text"]


def test_free_cash_flow_turning_negative_is_notable():
    def fcf(values):
        quarters = [f"2026-{m:02d}-30" for m in (3, 6, 9)][: len(values)]
        return {"hyperscaler_free_cash_flow": {"total": {q: {"ocf": 100, "capex": 100 - v, "fcf": v}
                                                          for q, v in zip(quarters, values)}}}
    before = stored(snap(fcf([40, 10])))
    changes = dc.changes(before, snap(fcf([40, 10, -31.8])))
    text = next(c for c in changes if c["text"].startswith("Hyperscaler free cash flow"))
    assert "−$31.8B for Q3 2026" in text["text"] and "turned negative" in text["notable"]


def test_cloud_revenue_reports_each_company():
    def cloud(aws):
        ends = ["2026-03-31", "2026-06-30", "2026-09-30"]
        return {"cloud_revenue": {"companies": {"AMZN": {"name": "AWS", "quarters": dict(zip(ends, aws))},
                                                "GOOGL": {"name": "Google Cloud", "quarters": {ends[0]: 20028}}}}}
    before = stored(snap(cloud([37587, 42232])))
    [change] = dc.changes(before, snap(cloud([37587, 42232, 45984])))
    assert change["text"].startswith("AWS revenue") and "$46.0B for Q3 2026" in change["text"]


def test_revision_in_same_period():
    before = stored(snap({"us_data_center_construction": construction({"2026-08": 90, "2026-09": 95, "2026-10": 100})}))
    [change] = dc.changes(before, snap({"us_data_center_construction": construction({"2026-08": 90, "2026-09": 95, "2026-10": 101})}))
    assert "revised from $100.0B to $101.0B" in change["text"]


def test_unreadable_metadata_is_reported_not_raised():
    facts, unreadable = dc.snapshot_from({"stablecoin_supply": {"oops": 1}})
    assert facts == {} and unreadable and unreadable[0].startswith("stablecoin_supply")


def test_daily_figure_at_a_low_against_month_ends_is_worded_as_such():
    def market(price, day):
        return {"crypto_market": {"as_of": day, "global": {"market_cap_usd_bn": 1800, "btc_price_usd": price, "btc_share_pct": 54.0,
                                  "volume_24h_usd_bn": 1, "market_cap_change_24h_pct": 0, "eth_share_pct": 10},
                                  "btc_month_end_usd": {"2026-10": 60000, "2026-11": 55000, "2026-12": 50000}}}
    before = stored(snap(market(49246, "2026-12-31")))
    [change] = dc.changes(before, snap(market(49187, "2027-01-01")))
    assert change["notable"] == ["below all of the previous 3 month-end prices"]
