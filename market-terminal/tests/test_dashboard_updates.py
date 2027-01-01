"""Check the quarterly review job, including a historical holdout with private data."""
import json
import os
from datetime import date
from pathlib import Path

import pytest

from app import dashboard_updates as updates, dashboard_sources as sources, space_decks

# The published figures through Q3 2026, kept so that refreshing the site cannot break these tests.
FROZEN = Path(__file__).parent / "fixtures" / "quarterly"


def holdout():
    data = updates.load(FROZEN)
    power = data["power"]
    q = power["quarters"].pop()
    assert q["q"] == "2026-Q3"
    del power["sources"][q["deck"]]
    del power["megapack"]
    data["nuclear"]["quarters"].pop()
    for name in ("RKLB", "IRDM", "PL", "starlink"):
        data["space"][name].pop()
    data["space"]["nine"] = []
    return data


@pytest.mark.skipif(not os.getenv("QUARTERLY_ARCHIVE"), reason="Requires local issuer documents")
def test_recreate_all_three_snapshots():
    baseline = holdout()
    archive = sources.Archive(os.environ["QUARTERLY_ARCHIVE"], False)
    result = updates.check(archive, baseline, date(2026, 12, 30))
    ready = [r for r in result["sources"] if r["status"] == "ready for review"]
    assert len(ready) == 8, [(r["ticker"],r.get("reason",r["status"])) for r in result["sources"]]
    assert all(len(r["sha256"]) == 64 for r in ready)
    assert baseline == holdout()
    rebuilt = {key: result["candidates"][file] for key, file in updates.FILES.items()}
    assert rebuilt == updates.load(FROZEN)
    assert not updates.check(archive, rebuilt, date(2026, 12, 30))["candidates"]


def test_calendar_boundaries_and_reruns(tmp_path):
    assert sources.shift("2026-Q4") == "2027-Q1"
    assert sources.shift("2027-Q1",-1) == "2026-Q4"
    assert sources.quarter_for_end("2027-01-31") == "2026-Q4"
    archive = sources.Archive(tmp_path, False)
    current = updates.load(FROZEN)
    result = updates.check(archive, current, date(2027, 1, 1))
    assert not result["candidates"]
    states = {item["ticker"]:item["status"] for item in result["sources"]}
    assert states.pop("PL") == "period open"
    assert len(states) == 7 and set(states.values()) == {"awaiting release"}
    updates.write_review(result, tmp_path)
    mtime = (tmp_path / "review.json").stat().st_mtime_ns
    updates.write_review(result, tmp_path)
    assert (tmp_path / "review.json").stat().st_mtime_ns == mtime
    assert json.loads((tmp_path / "review.json").read_text()) == result
    assert all(r["status"] == "overdue" for r in updates.check(archive, current, date(2027,5,15))["sources"])


def test_issuer_failure_doesnt_corrupt_other_domains(tmp_path, monkeypatch):
    sample = tmp_path / "example.htm"
    sample.write_text("Test")
    archive = sources.Archive(tmp_path, False)
    def docs(ticker, q):
        if ticker == "TSLA":
            raise ValueError("changed units")
        if ticker == "IRDM":
            return [(sample,"a"),(sample,"b")]
        return [(sample,"u")] if ticker in ("GEV","RKLB") else []
    monkeypatch.setattr(archive, "documents", docs)
    monkeypatch.setattr(updates, "parse", lambda t,q,*args: dict(q=q))
    baseline = holdout()
    result = updates.check(archive, baseline, date(2026,12,30))
    rows = {r["ticker"]: r for r in result["sources"] if r["status"] != "period open"}
    assert rows["TSLA"]["status"] == rows["IRDM"]["status"] == "review required"
    assert rows["GEV"]["status"] == "waiting for paired issuer"
    assert list(result["candidates"]) == ["space/history.json"]
    assert len(result["candidates"]["space/history.json"]["RKLB"]) == 15
    assert baseline == holdout()


def test_deck_discovery():
    template = '<div>{}<a href="/sites/default/files/gev_webcast_presentation_{}.pdf">Presentation</a></div>'
    html = template.format("4Q 2026", "01282027") + template.format("Investor Update", "12092026")
    assert list(sources.gev_links(html)) == ["2026-Q4"]
    cc = '<a href="/sites/default/files/CCO-2026-Q4-MDA.pdf">Report</a>'
    assert len(sources.ccj_links(cc,"2026-Q4")) == 1
    assert not sources.ccj_links(cc,"2026-Q3")


def test_spacex_first_quarter_and_invalid_periods():
    dates = "in millions (except where noted) Three Months Ended March 31, 2027 December 31, 2026 March 31, 2026 "
    text = (dates+"Customer launches (#) 1 2 3 Internal launches (#) 3 4 5 Total launches (#) 4 6 8 "
            "Mass to orbit (in metric tons) 8 9 10 "+dates+"Starlink consumer subscribers (# in millions, as of period end) "
            "8 6 5 Starlink consumer ARPU ($ per month) $3 $3 $2 Consumer revenues 10 20 30 "
            "Enterprise & government revenues 5 6 7 Connectivity revenues 15 26 37")
    assert space_decks.spacex_report(text,"2027-Q1","url")["launches"] == [4,6,8]
    for bad in [text.replace("Three Months","Twelve Months"), text.replace("December 31","September 30"),
                text.replace("15 26 37","25 26 37"), text.replace("4 6 8","5 6 8")]:
        with pytest.raises(ValueError):
            space_decks.spacex_report(bad, "2027-Q1", "url")


def test_other_filings_in_the_quarter_are_ignored(tmp_path):
    results, deliveries = tmp_path / "results.htm", tmp_path / "deliveries.htm"
    results.write_text("<p>Storage deployed (GWh) 10.4 9.6 12.5 14.2 13.7</p>")
    deliveries.write_text("<p>In the first quarter we deployed 8.8 GWh of energy storage products</p>")
    docs = [(results, "a"), (deliveries, "b")]
    assert updates.results_only("TSLA", docs) == [(results, "a")]
    with pytest.raises(ValueError, match="not out yet"):
        updates.results_only("TSLA", docs[1:])
    assert updates.results_only("GEV", docs) == docs
    assert updates.results_only("TSLA", []) == []


def test_apply_writes_only_what_was_reviewed(tmp_path):
    site, review = tmp_path / "lib", tmp_path / "review"
    before = holdout()
    for key, name in updates.FILES.items():
        (site / name).parent.mkdir(parents=True, exist_ok=True)
        (site / name).write_text(json.dumps(before[key], indent=2) + "\n")
    after = updates.load(FROZEN)["space"]
    result = dict(checked="2026-12-30", sources=[dict(ticker="RKLB", end="2026-09-30", status="ready for review")],
                  candidates={"space/history.json": after},
                  baseline={updates.FILES[k]: updates.fingerprint(v) for k, v in before.items()})
    updates.write_review(result, review)
    assert updates.apply(review, site) == ["RKLB"]
    assert updates.load(site) == dict(before, space=after)
    # The site has moved on from the review, so applying it twice is refused.
    with pytest.raises(SystemExit, match="changed since"):
        updates.apply(review, site)
    with pytest.raises(SystemExit, match="Nothing to apply"):
        updates.apply(tmp_path / "none", site)
    assert any(place.startswith("space/Launch.tsx") for place, _ in updates.captions(["RKLB"]))


def test_live_snapshots_are_complete():
    live = updates.load()
    for rows in (live["power"]["quarters"], live["nuclear"]["quarters"], live["space"]["RKLB"],
                 live["space"]["IRDM"], live["space"]["starlink"]):
        quarters = [r["q"] for r in rows]
        assert quarters[-1] >= "2026-Q3"
        assert all(sources.shift(a) == b for a, b in zip(quarters, quarters[1:]))
    for r in live["power"]["quarters"]:
        assert r["deck"] in live["power"]["sources"] and r["storage"]["url"].startswith("https://www.sec.gov/")
    for r in live["nuclear"]["quarters"]:
        assert 0 < r["factor"] <= 100 and min(r["gwh"], r["production"], r["sales"]) > 0
    for r in live["space"]["PL"]:
        assert "backlog_k" not in r or r["rpo_k"] + r["cancel_k"] == r["backlog_k"]
