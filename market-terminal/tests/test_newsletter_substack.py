import json
from datetime import date

from app import newsletters as n


def fake_lookup(key):
    if key == "@gone":
        raise ValueError("no such user")
    return {"@kyla": {"feed": "https://kyla.substack.com/feed", "name": "Kyla's Newsletter"},
            "@chipstrat": {"feed": "https://www.chipstrat.com/feed", "name": "Chipstrat"},
            "pub/a16z": {"feed": "https://a16z.substack.com/feed", "name": "a16z"}}[key]


def test_substack_links_become_feeds_once(tmp_path):
    cache = tmp_path / "feeds.json"
    entries = [{"name": "Kyla Scanlon", "feed": "https://kyla.substack.com/feed", "categories": ["macro"]},
               {"substack": "@kyla", "categories": ["macro"]},
               {"substack": "@chipstrat", "categories": ["ai"]},
               {"substack": "pub/a16z", "categories": []},
               {"substack": "@gone", "categories": []}]
    out, missing = n.resolve(entries, cache, fake_lookup, date(2027, 1, 1))
    assert [e["name"] for e in out] == ["Kyla Scanlon", "Chipstrat", "a16z"]      # duplicate feed dropped
    assert out[1]["feed"] == "https://www.chipstrat.com/feed"
    assert missing == [{"newsletter": "@gone", "error": "ValueError: no such user"}]
    assert json.loads(cache.read_text())["@chipstrat"]["resolved"] == "2027-01-01"

    def no_calls(key):
        raise AssertionError("looked up again")
    again, _ = n.resolve(entries[:4], cache, no_calls, date(2027, 1, 20))
    assert len(again) == 3


def test_stale_answer_is_kept_when_lookup_fails(tmp_path):
    cache = tmp_path / "feeds.json"
    cache.write_text(json.dumps({"@gone": {"feed": "https://old.substack.com/feed", "name": "Old", "resolved": "2026-01-01"}}))
    out, missing = n.resolve([{"substack": "@gone"}], cache, fake_lookup, date(2027, 1, 1))
    assert out[0]["feed"] == "https://old.substack.com/feed" and not missing


def test_profile_lookup_uses_custom_domain():
    class R:
        def __init__(self, data): self.data = data
        def raise_for_status(self): pass
        def json(self): return self.data
    profile = {"name": "Austin Lyons", "primaryPublication": {"name": "Chipstrat", "subdomain": "chipstrat",
               "custom_domain": "www.chipstrat.com", "custom_domain_optional": False}}
    got = n.lookup_substack("@chipstrat", get=lambda url, **kw: R(profile))
    assert got == {"feed": "https://www.chipstrat.com/feed", "name": "Chipstrat"}


def test_config_loads_and_every_substack_key_is_valid():
    entries = n.load_config()
    keys = [e["substack"] for e in entries if e.get("substack")]
    assert len(keys) == 189 and len(set(keys)) == 189
    assert all(k.startswith("@") or k.startswith("pub/") for k in keys)
    from app.podcasts import CATEGORIES
    assert all(c in CATEGORIES for e in entries for c in e.get("categories") or [])
