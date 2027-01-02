import array
import math
import shutil
import wave
from datetime import date
from pathlib import Path
from unittest import mock

import pytest

from app import audio_brief as ab, briefing

BRIEF = """# Daily briefing — Saturday 2 January 2027

*Written by Claude (sonnet).*

**Exchange revenue is recovering as trading returns.**

## Needs your attention

- **Coinbase results** Revenue rose 45%. ([The Block](https://l))

## How to talk about today

- **Coinbase results** ([The Block](https://l))
    *What, So what, Now what*

    - **What:** Coinbase revenue rose 45% to $2.1bn.
    - **So what:** Trading activity is back.
    - **Now what:** Watch subscription revenue.

## News

1. **[Coinbase revenue rose 45% to $2.1bn](https://l)** — The Block · [Crypto](https://x).  
   Signals a broad recovery in trading.

## System health

No failed runs in the last 26 hours.
"""


def test_script_reads_the_private_briefing_without_links_or_health():
    text = ab.script_from_briefing(BRIEF, date(2027, 1, 2))
    assert text.startswith("Good morning. This is your audio briefing for Saturday 2 January 2027.")
    assert "First: Coinbase results. Framed as What, So what, Now what." in text
    assert "What. Coinbase revenue rose 45 per cent to 2.1 billion dollars." in text
    assert "from The Block. Signals a broad recovery" in text
    assert "Needs your attention. Coinbase results. Revenue rose 45 per cent." in text
    assert "One topic." in text
    assert "http" not in text and "[" not in text and "failed runs" not in text


def test_chunks_keep_every_word_and_respect_the_limit():
    text = " ".join(f"Sentence number {i} has a few words in it, and then some more words after the comma." for i in range(20))
    for limit in (40, 120):
        parts = ab.chunks(text, limit)
        assert all(len(p.split()) <= limit for p in parts)
        assert " ".join(parts).split() == text.split()
    assert ab.chunks("one two three four five six", 2) == ["one two", "three four", "five six"]


def tone(path: Path, seconds: float, amp: int = 8000):
    n = int(seconds * ab.SAMPLE_RATE)
    data = array.array("h", (int(amp * math.sin(2 * math.pi * 220 * i / ab.SAMPLE_RATE)) for i in range(n)))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(ab.SAMPLE_RATE)
        w.writeframes(data.tobytes())


def test_chunk_checks(tmp_path):
    tone(tmp_path / "a.wav", 3.0)
    tone(tmp_path / "quiet.wav", 3.0, amp=10)
    ok = ab.wav_stats(tmp_path / "a.wav")
    assert ab.check_chunk("ten words " * 5, ok) is None
    assert "silent" in ab.check_chunk("a few words here", ab.wav_stats(tmp_path / "quiet.wav"))
    assert "cut off" in ab.check_chunk("word " * 40, ok)
    assert ab.join([tmp_path / "a.wav", tmp_path / "a.wav"], tmp_path / "j.wav") == 2 * ok["frames"] + int(ab.GAP_SECONDS * ab.SAMPLE_RATE)


def test_asr_checks():
    assert ab.asr_problems("the market rallied on strong earnings", "The market rallied on strong earnings.") == []
    assert "ends early" in ab.asr_problems("the market rallied on strong earnings today", "the market rallied")
    looped = "prices rose again " * 4
    assert any("repeated" in p for p in ab.asr_problems("prices rose", looped))


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_make_end_to_end_with_a_fake_voice(tmp_path):
    def fake_render(backend, voice, texts, work):
        paths = []
        for n, t in enumerate(texts):
            tone(work / f"raw{n:03d}.wav", max(0.6, len(t.split()) / 2.5))
            paths.append(work / f"raw{n:03d}.wav")
        return paths
    with mock.patch.object(ab, "FFMPEG", shutil.which("ffmpeg")), mock.patch.object(ab, "render_system", fake_render):
        record = ab.make(ab.script_from_briefing(BRIEF, date(2027, 1, 2)), date(2027, 1, 2), "say", out_dir=tmp_path)
    assert (tmp_path / "2027-01-02.mp3").exists() and record["voice"] == "Daniel"
    assert record["seconds"] > 5 and "frame counts match" in record["checks"]
