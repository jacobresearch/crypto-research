from unittest import mock

import pytest

from app import tagging
from app.llm import LLMResult


def test_sector_list_loads_and_is_versioned(tmp_path):
    sectors, version = tagging.load_sectors()
    slugs = [s["slug"] for s in sectors]
    assert "ai" in slugs and "space-economy" in slugs and len(version) == 12
    bad = tmp_path / "s.yaml"
    bad.write_text("sectors:\n  - {slug: ai, name: AI, about: x}\n  - {slug: ai, name: AI2, about: y}\n")
    with pytest.raises(ValueError):
        tagging.load_sectors(bad)
    changed = tmp_path / "c.yaml"
    changed.write_text(tagging.SECTORS_PATH.read_text() + "\n  - {slug: vr, name: VR, about: Virtual reality headsets.}\n")
    assert tagging.load_sectors(changed)[1] != version  # adding a sector re-tags everything


def test_tags_are_checked_against_the_sector_list():
    sectors, version = tagging.load_sectors()
    rows = [(11, "podcast_episode", "BG2", "Inference economics", "About GPU costs"),
            (12, "news_article", "The Block", "Bitcoin ETF flows", None)]
    reply = LLMResult("", "ollama", "qwen3:8b", data={"items": [
        {"id": "i1", "sectors": ["ai", "ai", "vr", "energy", "macro", "crypto"], "relevance": 9},
        {"id": "i7", "sectors": ["crypto"], "relevance": 4}]})
    out = tagging.tag_batch(rows, sectors, version, call=mock.Mock(return_value=reply))
    assert list(out) == [11]  # the unknown ID is ignored; item 12 waits for the next run
    assert out[11]["sectors"] == ["ai", "energy", "macro"] and out[11]["relevance"] == 5
    assert out[11]["taxonomy"] == version
    assert "vr" not in tagging.schema(sectors)["properties"]["items"]["items"]["properties"]["sectors"]["items"]["enum"]
