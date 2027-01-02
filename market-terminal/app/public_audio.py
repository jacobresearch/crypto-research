"""The public audio brief: the published Daily Briefing read aloud on jacobjoseph.net/briefing.

    python -m app.public_audio                      # the newest published briefing
    python -m app.public_audio --date 2027-01-02
    python -m app.public_audio --date 2027-01-02 --script-only

Reads only what is already public: website/content/briefings/<date>.json, as published by
app.publish after approval. It never reads the private briefing, the knowledge base or
"How to talk about today". Writes website/public/audio/briefings/<date>.mp3 (mono, 48 kbps).

Voice: Kokoro-82M (Apache 2.0), British male voice bm_george by default, set up once with
scripts/setup_kokoro.py. The Mac's system voices (Daniel) are not used here: Apple licenses
them for personal, non-commercial use only and forbids publishing them.

The same checks as the private brief are applied before a file is kept: every chunk rendered,
none silent, each spoken at a plausible rate, and the MP3 decodes to the joined length.
"""
import argparse
import html as htmllib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Optional

from app.audio_brief import FFMPEG, check_chunk, chunks, clean, decoded_seconds, join, normalise, speakable, wav_stats

ROOT = Path(__file__).resolve().parents[2]
BRIEFINGS = ROOT / "website/content/briefings"
OUT_DIR = ROOT / "website/public/audio/briefings"
KOKORO_PYTHON = os.environ.get("KOKORO_PYTHON", str(ROOT / ".venv-kokoro/bin/python"))
KOKORO_MODELS = os.environ.get("KOKORO_MODELS", str(ROOT / "state/kokoro"))
KOKORO_SCRIPT = ROOT / "scripts/kokoro_tts.py"
VOICE = os.environ.get("PUBLIC_BRIEF_VOICE", "bm_george")
MAX_NEWS = 5
CHUNK_WORDS = 60


def text_of(fragment: str) -> str:
    fragment = re.sub(r"<br\s*/?>", " ", fragment)
    return clean(htmllib.unescape(re.sub(r"<[^>]+>", "", fragment)))


def section(html: str, title: str) -> list:
    """The <li> items under an <h2>, as plain text."""
    m = re.search(rf"<h2>{re.escape(title)}</h2>(.*?)(?=<h2>|\Z)", html, re.S)
    return re.findall(r"<li>(.*?)</li>", m.group(1), re.S) if m else []


def script_from_public(briefing: dict, day: date) -> str:
    parts = [f"This is Jacob Joseph's Daily Briefing for {day:%A} {day.day} {day:%B %Y}."]
    if briefing.get("standfirst"):
        parts.append(clean(briefing["standfirst"]))
    html = briefing.get("html", "")
    matters = section(html, "What matters today")
    if matters:
        parts.append("What matters today.")
        for item in matters:
            head = re.search(r"<strong>(.*?)</strong>", item, re.S)
            title = text_of(head.group(1)) if head else ""
            body = text_of(item[head.end():] if head else item)
            body = re.sub(r"\s*\([^()]*\)\s*$", "", body)  # the trailing source list
            parts.append(f"{title.rstrip('.')}. {body}" if title else body)
    news = section(html, "News")[:MAX_NEWS]
    if news:
        parts.append("In the news.")
        for item in news:
            head = re.search(r"<strong>(.*?)</strong>", item, re.S)
            title = text_of(head.group(1)) if head else ""
            rest = item[head.end():] if head else item
            source = re.match(r"\s*—\s*([^·<]+)", htmllib.unescape(rest))
            summary = text_of(rest.split("<br", 1)[1]) if "<br" in rest else ""
            summary = re.sub(r"^\s*/?>\s*", "", summary)
            line = f"{title.rstrip('.')}, from {source.group(1).strip()}." if source else f"{title.rstrip('.')}."
            parts.append(f"{line} {summary}".strip())
    parts.append("Sources and links for everything in this briefing are on the page at jacob joseph dot net. "
                 "This briefing is not investment advice.")
    return speakable(" ".join(p.strip() for p in parts if p.strip()))


def render(texts: list, workdir: Path, voice: str = VOICE) -> list:
    if not Path(KOKORO_PYTHON).exists():
        # First run on this machine: set the voice up (about 350 MB, once).
        subprocess.run([sys.executable, str(ROOT / "scripts/setup_kokoro.py")], check=True, timeout=3600)
    env = dict(os.environ, OMP_NUM_THREADS="2")
    done = subprocess.run([KOKORO_PYTHON, str(KOKORO_SCRIPT), "--out", str(workdir), "--models", KOKORO_MODELS,
                           "--voice", voice], input=json.dumps(texts), capture_output=True, text=True,
                          timeout=3600, env=env)
    if done.returncode != 0:
        raise RuntimeError(f"Kokoro failed: {(done.stderr or done.stdout).strip()[-400:]}")
    return [workdir / f"raw{n:03d}.wav" for n in range(len(texts))]


def make(day: date, out_dir: Path = OUT_DIR) -> Path:
    source = BRIEFINGS / f"{day.isoformat()}.json"
    if not source.exists():
        raise FileNotFoundError(f"no published briefing for {day}: {source}")
    script = script_from_public(json.loads(source.read_text()), day)
    texts = chunks(script, CHUNK_WORDS)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{day.isoformat()}.mp3"
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        raws = render(texts, work)
        parts = []
        for n, (text, raw) in enumerate(zip(texts, raws)):
            if not raw.exists():
                raise RuntimeError(f"chunk {n} was not rendered")
            norm = work / f"n{n:03d}.wav"
            normalise(raw, norm)
            problem = check_chunk(text, wav_stats(norm))
            if problem:
                raise RuntimeError(f"chunk {n}: {problem}: {text[:80]}")
            parts.append(norm)
        joined = work / "joined.wav"
        frames = join(parts, joined)
        seconds = frames / 24000
        tmp_mp3 = work / "brief.mp3"
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(joined), "-ac", "1", "-codec:a", "libmp3lame",
                        "-b:a", "48k", str(tmp_mp3)], check=True, timeout=600)
        if abs(decoded_seconds(tmp_mp3) - seconds) > 1.0:
            raise RuntimeError("the MP3 does not decode to the full length")
        tmp_mp3.replace(out)
    return out


def newest() -> date:
    files = sorted(BRIEFINGS.glob("*.json"))
    if not files:
        raise FileNotFoundError("no published briefings")
    return date.fromisoformat(files[-1].stem)


def main(argv: Optional[list] = None) -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--date")
    p.add_argument("--script-only", action="store_true")
    p.add_argument("--commit", action="store_true", help="commit and push the MP3 (used after publishing)")
    p.add_argument("--missing", action="store_true", help="read aloud any of the last 3 published briefings without audio")
    a = p.parse_args(argv)
    if a.missing:
        for f in sorted(BRIEFINGS.glob("*.json"))[-3:]:
            day = date.fromisoformat(f.stem)
            if not (OUT_DIR / f"{day.isoformat()}.mp3").exists():
                out = make(day)
                print(out)
                if a.commit:
                    commit(out, day)
        return
    day = date.fromisoformat(a.date) if a.date else newest()
    if a.script_only:
        print(script_from_public(json.loads((BRIEFINGS / f"{day.isoformat()}.json").read_text()), day))
        return
    out = make(day)
    print(out)
    if a.commit:
        commit(out, day)


def commit(path: Path, day: date) -> None:
    from app.publish import REPO, git
    relative = str(path.relative_to(REPO))
    git("add", relative)
    git("commit", "-m", f"Audio: Daily Briefing {day.isoformat()}\n\nThe published briefing read aloud (Kokoro, {VOICE}).", "--", relative)
    try:
        git("push", "origin", "main")
    except RuntimeError:
        git("pull", "--rebase", "--autostash", "origin", "main")
        git("push", "origin", "main")


if __name__ == "__main__":
    main(sys.argv[1:])
