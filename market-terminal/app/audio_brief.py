"""The daily audio brief: the private morning briefing read aloud, for the terminal.

    python -m app.run app.audio_brief                         # today's briefing, default voice
    python -m app.audio_brief --date 2027-01-02 --script-only   # print the spoken script only
    python -m app.audio_brief --voice-backend nano             # Chatterbox Nano (after setup_nano.py)
    python -m app.audio_brief --voice-backend say --voice Daniel
    python -m app.audio_brief --voice-backend espeak-ng --voice en-gb
    python -m app.audio_brief --verify-asr                     # also transcribe and compare

Writes pipeline/audio_out/briefs/<date>.mp3 with the script (.txt) and a record of the checks (.json)
beside it. Private: it reads the private briefing, including "How to talk about today", and is
served only by the terminal. Nothing here is published.

Voices. The default is Kokoro's British voice George (bm_george), the same voice as the public audio
brief on the website, because Jacob is also learning British English. If Kokoro fails, the Mac's
British voice Daniel reads it instead.
Chatterbox Nano (Resemble AI, MIT licence, runs offline on two CPU threads) is available after
scripts/setup_nano.py; its built-in voice is not British. espeak-ng is the Linux fallback.

Checks, before a file is kept: every text chunk is rendered (none dropped); each chunk is long enough,
not silent, and spoken at a plausible rate (too fast means cut off, too slow means repeats or gaps);
the joined file has exactly the frames of its parts; the MP3 decodes fully at the same length. With
--verify-asr, Whisper transcribes chunks (every chunk for Nano, the first and last for system voices)
and checks word coverage, repetition and that each chunk ends where its text ends. Listen before
relying on it.
"""
import argparse
import array
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from datetime import date
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "pipeline/audio_out/briefs"
NANO_SCRIPT = ROOT / "scripts/nano_tts.py"
NANO_PYTHON = os.environ.get("NANO_PYTHON", str(ROOT / ".venv-nano/bin/python"))
NANO_MODELS = os.environ.get("NANO_MODELS", str(ROOT / "state/chatterbox-nano"))
NANO_VOICE_ID = "chatterbox-nano-default-native-v1"
FFMPEG = shutil.which("ffmpeg") or str(Path.home() / ".local/bin/ffmpeg")
# Kokoro's British voice "George" is the default, the same voice as the public audio brief on the
# website (app.public_audio, set up by scripts/setup_kokoro.py). The Mac's Daniel is the fallback.
DEFAULTS = {"kokoro": "bm_george", "say": "Daniel", "nano": NANO_VOICE_ID, "espeak-ng": "en-gb"}
CHUNK_WORDS = {"kokoro": 60, "nano": 40, "say": 120, "espeak-ng": 120}  # Nano drops or repeats speech in long chunks
SAMPLE_RATE = 24000
GAP_SECONDS = 0.35
MIN_RMS = 150          # of 32767: quieter than this is silence
MIN_WPS, MAX_WPS = 0.9, 5.0
MAX_ITEMS = {"news": 6, "media": 3}


# --- The spoken script ------------------------------------------------------------------

def clean(text: str) -> str:
    """Markdown to plain speech: no links, emphasis, escapes or trailing citations."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)          # [text](url) -> text
    text = re.sub(r"\\([\[\]<>*_`])", r"\1", text)                  # briefing escapes
    text = re.sub(r"[*_`]", "", text)
    text = re.sub(r"\s*\((?:[^()]*;)*[^()]*\)\s*$", "", text) if text.rstrip().endswith(")") else text
    return re.sub(r"\s+", " ", text).strip()


def speakable(text: str) -> str:
    """Figures and abbreviations in the form a voice reads well."""
    units = {"bn": "billion", "b": "billion", "m": "million", "k": "thousand", "tn": "trillion", "t": "trillion"}
    money = {"$": "dollars", "£": "pounds", "€": "euros"}

    def amount(match: re.Match) -> str:
        unit = units.get((match.group(3) or "").lower(), (match.group(3) or "").lower())
        return " ".join(p for p in (match.group(2), unit, money[match.group(1)]) if p)
    text = re.sub(r"([$£€])(\d+(?:,\d{3})*(?:\.\d+)?)(?:\s?(bn|tn|trillion|billion|million|[bmkt])\b)?", amount, text, flags=re.I)
    text = re.sub(r"\(-(\d)", r"(down \1", text)
    text = re.sub(r"\(\+(\d)", r"(up \1", text)
    text = re.sub(r"(\d)\s?%", r"\1 per cent", text)
    text = re.sub(r"(\d)\s?bp\b", r"\1 basis points", text)
    for short, long in (("YoY", "year on year"), ("QoQ", "quarter on quarter"), (" vs ", " versus "), ("&", "and"),
                        ("e.g.", "for example"), ("i.e.", "that is"), ("—", ","), ("·", ",")):
        text = text.replace(short, long)
    return re.sub(r"\s+", " ", text).strip()


def sections(markdown: str) -> dict:
    out, title = {}, None
    for line in markdown.splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
            out[title] = []
        elif title:
            out[title].append(line)
    return out


def script_from_briefing(markdown: str, day: date) -> str:
    """The briefing as something to listen to: headline, how to talk about today, what needs
    attention, the top news and the best podcast, newsletter and report picks."""
    parts = [f"Good morning. This is your audio briefing for {day:%A} {day.day} {day:%B %Y}."]
    bold = re.search(r"^\*\*(.+)\*\*\s*$", markdown, re.M)
    if bold:
        parts.append(f"The headline: {clean(bold.group(1))}")
    found = sections(markdown)

    talk = found.get("How to talk about today", [])
    topics, current = [], None
    for line in talk:
        top = re.match(r"^- (.+)", line)
        sub = re.match(r"^\s{2,}- \*\*([^*]+):\*\*\s*(.+)", line)
        frame = re.match(r"^\s{2,}\*([^*]+)\*\s*$", line)
        if top:
            current = {"topic": clean(top.group(1)), "framework": "", "parts": []}
            topics.append(current)
        elif frame and current:
            current["framework"] = frame.group(1).strip()
        elif sub and current:
            current["parts"].append(f"{sub.group(1).strip()}. {clean(sub.group(2))}")
    if topics:
        count = ["One", "Two", "Three"][len(topics) - 1] if len(topics) <= 3 else str(len(topics))
        parts.append(f"How to talk about today. {count} topic{'s' if len(topics) != 1 else ''}.")
        for n, t in enumerate(topics, 1):
            lead = ["First", "Second", "Third"][n - 1] if n <= 3 else f"Topic {n}"
            parts.append(f"{lead}: {t['topic']}." + (f" Framed as {t['framework']}." if t["framework"] else ""))
            parts += t["parts"]

    attention = [clean(re.sub(r"^\*\*(.+?)\*\*\s*", r"\1. ", l[2:])) for l in found.get("Needs your attention", [])
                 if l.startswith("- ")]
    if attention:
        parts.append("Needs your attention.")
        parts += attention

    news = []
    lines = found.get("News", [])
    for i, line in enumerate(lines):
        m = re.match(r"^\d+\. \*\*\[(.+?)\]\([^)]*\)\*\*\s*—\s*([^·.]+)", line)
        if m:
            why = lines[i + 1].strip() if i + 1 < len(lines) and lines[i + 1].startswith("   ") else ""
            news.append(f"{clean(m.group(1))}, from {clean(m.group(2))}. {clean(why)}".strip())
    if news:
        parts.append("The news.")
        parts += news[: MAX_ITEMS["news"]]

    for heading, spoken in (("From podcasts", "From podcasts."), ("From newsletters", "From newsletters."),
                            ("From reports", "From reports.")):
        items = [clean(l[2:]) for l in found.get(heading, []) if l.startswith("- ")]
        if items:
            parts.append(spoken)
            parts += items[: MAX_ITEMS["media"]]

    parts.append("That's the briefing. The full version, with links, is on your terminal.")
    return speakable(" ".join(p if p.endswith((".", "?", "!")) else p + "." for p in parts if p))


def chunks(text: str, max_words: int) -> list:
    """Sentences packed into chunks of at most max_words; a long sentence is split at commas, then hard."""
    pieces = []
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        words = sentence.split()
        if len(words) <= max_words:
            pieces.append(sentence)
            continue
        part: list = []
        for clause in re.split(r"(?<=,)\s+", sentence):
            cw = clause.split()
            while len(cw) > max_words:
                pieces.append(" ".join(cw[:max_words]))
                cw = cw[max_words:]
            if len(part) + len(cw) > max_words and part:
                pieces.append(" ".join(part))
                part = []
            part += cw
        if part:
            pieces.append(" ".join(part))
    out, current = [], []
    for piece in pieces:
        n = len(piece.split())
        if current and len(" ".join(current).split()) + n > max_words:
            out.append(" ".join(current))
            current = []
        current.append(piece)
    if current:
        out.append(" ".join(current))
    return out


# --- Voices ---------------------------------------------------------------------------

def render_system(backend: str, voice: str, texts: list, workdir: Path) -> list:
    paths = []
    for n, text in enumerate(texts):
        src, raw = workdir / f"c{n:03d}.txt", workdir / f"raw{n:03d}.wav"
        src.write_text(text)
        if backend == "say":
            command = ["/usr/bin/say", "-v", voice, "-f", str(src), "-o", str(raw),
                       "--file-format=WAVE", f"--data-format=LEI16@{SAMPLE_RATE}"]
        else:
            command = [shutil.which("espeak-ng") or "espeak-ng", "-v", voice, "-f", str(src), "-w", str(raw)]
        subprocess.run(command, check=True, timeout=300, capture_output=True)
        paths.append(raw)
    return paths


def render_nano(texts: list, workdir: Path) -> list:
    if not Path(NANO_PYTHON).exists():
        raise RuntimeError(f"Chatterbox Nano is not set up ({NANO_PYTHON} missing): run scripts/setup_nano.py")
    env = dict(os.environ, NANO_MODELS=NANO_MODELS, HF_HUB_OFFLINE="1", OMP_NUM_THREADS="2")
    done = subprocess.run([NANO_PYTHON, str(NANO_SCRIPT), "--out", str(workdir), "--threads", "2"],
                          input=json.dumps(texts), capture_output=True, text=True, timeout=3600, env=env)
    if done.returncode != 0:
        raise RuntimeError(f"Chatterbox Nano failed: {(done.stderr or done.stdout).strip()[-400:]}")
    return [workdir / f"raw{n:03d}.wav" for n in range(len(texts))]


def normalise(src: Path, dst: Path) -> None:
    """Any WAV to 16-bit mono at SAMPLE_RATE, so the chunks join exactly."""
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", str(SAMPLE_RATE),
                    "-sample_fmt", "s16", str(dst)], check=True, timeout=300)


# --- Checks ---------------------------------------------------------------------------

def wav_stats(path: Path) -> dict:
    with wave.open(str(path)) as w:
        frames, rate, width = w.getnframes(), w.getframerate(), w.getsampwidth()
        data = array.array("h", w.readframes(frames)) if width == 2 else array.array("h")
    rms = math.sqrt(sum(s * s for s in data[::8]) / max(1, len(data[::8]))) if data else 0.0
    return {"frames": frames, "seconds": frames / rate if rate else 0.0, "rms": rms}


def check_chunk(text: str, stats: dict) -> Optional[str]:
    words = len(text.split())
    if stats["seconds"] < 0.4:
        return f"too short ({stats['seconds']:.2f}s)"
    if stats["rms"] < MIN_RMS:
        return "silent"
    rate = words / stats["seconds"]
    if rate > MAX_WPS:
        return f"spoken too fast for its text ({rate:.1f} words/s): probably cut off"
    if rate < MIN_WPS and stats["seconds"] > 4:
        return f"too slow for its text ({rate:.1f} words/s): probably repeated or padded"
    return None


def join(parts: list, out: Path) -> int:
    """Concatenates normalised chunks with a short gap. Returns the frames written."""
    gap = array.array("h", [0] * int(GAP_SECONDS * SAMPLE_RATE)).tobytes()
    total = 0
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SAMPLE_RATE)
        for n, part in enumerate(parts):
            with wave.open(str(part)) as r:
                frames = r.readframes(r.getnframes())
            w.writeframes(frames)
            total += len(frames) // 2
            if n < len(parts) - 1:
                w.writeframes(gap)
                total += len(gap) // 2
    return total


def decoded_seconds(path: Path) -> float:
    """Decodes the whole file (an error means a broken file) and returns its length."""
    done = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-f", "null", "-"], capture_output=True, text=True, timeout=300)
    if done.returncode != 0 or done.stderr.strip():
        raise RuntimeError(f"{path.name} does not decode cleanly: {done.stderr.strip()[:200]}")
    probe = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True, timeout=60).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", probe)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def words_of(text: str) -> list:
    return re.findall(r"[a-z0-9]+", text.lower())


def asr_problems(text: str, heard: str) -> list:
    """Coverage, repetition and ending checks of one chunk against its transcript."""
    want, got = words_of(text), words_of(heard)
    problems = []
    if want:
        coverage = sum(1 for w in set(want) if w in set(got)) / len(set(want))
        if coverage < 0.8:
            problems.append(f"only {coverage:.0%} of the words heard")
    grams = [" ".join(got[i:i + 4]) for i in range(max(0, len(got) - 3))]
    repeated = {g for g in grams if grams.count(g) >= 3 and g not in " ".join(want)}
    if repeated:
        problems.append(f"repeated: {sorted(repeated)[0]}")
    if len(want) >= 3 and not set(want[-2:]) & set(got[-8:]):
        problems.append("ends early")
    return problems


def transcribe(path: Path) -> str:
    """Whisper base, from the local cache only (mlx_whisper on the Mac, openai-whisper elsewhere)."""
    try:
        import mlx_whisper  # type: ignore
        return mlx_whisper.transcribe(str(path), path_or_hf_repo="mlx-community/whisper-base-mlx")["text"]
    except ImportError:
        pass
    try:
        import whisper  # type: ignore
    except ImportError:
        raise RuntimeError("--verify-asr needs mlx_whisper or openai-whisper with cached base weights")
    return whisper.load_model("base").transcribe(str(path))["text"]


# --- Making the brief -------------------------------------------------------------------

def make(text: str, day: date, backend: str = "kokoro", voice: Optional[str] = None, verify_asr: bool = False,
         out_dir: Path = OUT_DIR) -> dict:
    voice = voice or DEFAULTS[backend]
    texts = chunks(text, CHUNK_WORDS[backend])
    record: dict = {"date": day.isoformat(), "backend": backend, "voice": voice, "chunks": len(texts),
                    "words": len(text.split()), "checks": []}
    with tempfile.TemporaryDirectory(prefix="brief-") as tmp:
        work = Path(tmp)
        if backend == "kokoro":
            from app.public_audio import render as render_kokoro
            raws = render_kokoro(texts, work, voice)
        elif backend == "nano":
            raws = render_nano(texts, work)
        else:
            raws = render_system(backend, voice, texts, work)
        if len(raws) != len(texts) or not all(p.exists() for p in raws):
            raise RuntimeError("a text chunk produced no audio")
        parts, expected = [], 0
        for n, (raw, chunk_text) in enumerate(zip(raws, texts)):
            part = work / f"n{n:03d}.wav"
            normalise(raw, part)
            stats = wav_stats(part)
            problem = check_chunk(chunk_text, stats)
            if problem:
                raise RuntimeError(f"chunk {n + 1} of {len(texts)} {problem}: {chunk_text[:60]}")
            parts.append(part)
            expected += stats["frames"]
        if verify_asr:
            sample = range(len(parts)) if backend == "nano" else sorted({0, len(parts) - 1})
            for n in sample:
                problems = asr_problems(texts[n], transcribe(parts[n]))
                if problems:
                    raise RuntimeError(f"chunk {n + 1} failed the transcription check: {'; '.join(problems)}")
            record["checks"].append(f"transcription checked on {len(sample)} chunk(s)")
        joined = work / "brief.wav"
        written = join(parts, joined)
        expected += int(GAP_SECONDS * SAMPLE_RATE) * (len(parts) - 1)
        if written != expected or wav_stats(joined)["frames"] != expected:
            raise RuntimeError(f"joined audio has {written} frames, expected {expected}")
        out_dir.mkdir(parents=True, exist_ok=True)
        mp3 = out_dir / f"{day.isoformat()}.mp3"
        tmp_mp3 = work / "brief.mp3"
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(joined), "-codec:a", "libmp3lame", "-b:a", "96k",
                        str(tmp_mp3)], check=True, timeout=600)
        seconds = expected / SAMPLE_RATE
        heard = decoded_seconds(tmp_mp3)
        if abs(heard - seconds) > max(0.5, seconds * 0.02):
            raise RuntimeError(f"MP3 is {heard:.1f}s, expected {seconds:.1f}s")
        shutil.move(str(tmp_mp3), mp3)
    record.update(seconds=round(seconds, 1), file=mp3.name)
    record["checks"] += [f"{len(texts)} chunks rendered, none silent or cut off", "frame counts match",
                         "MP3 decodes fully at the expected length"]
    (out_dir / f"{day.isoformat()}.txt").write_text(text + "\n")
    (out_dir / f"{day.isoformat()}.json").write_text(json.dumps(record, indent=1))
    return record


def latest_briefing(day: Optional[date] = None) -> tuple:
    from app.ingestion.agentic import connect
    conn = connect()
    try:
        with conn.cursor() as cur:
            if day:
                cur.execute("SELECT briefing_date, markdown FROM briefings WHERE briefing_date = %s;", (day,))
            else:
                cur.execute("SELECT briefing_date, markdown FROM briefings ORDER BY briefing_date DESC LIMIT 1;")
            row = cur.fetchone()
    finally:
        conn.close()
    if not row:
        raise SystemExit("No briefing found.")
    return row


KEEP_BRIEFS_DAYS = 30


def prune_old_briefs(days: int = KEEP_BRIEFS_DAYS) -> int:
    """The private audio briefs (MP3, script, checks) are kept for 30 days."""
    from datetime import timedelta
    cutoff = date.today() - timedelta(days=days)
    removed = 0
    for path in OUT_DIR.glob("*") if OUT_DIR.exists() else []:
        try:
            day = date.fromisoformat(path.name[:10])
        except ValueError:
            continue
        if day < cutoff:
            path.unlink(missing_ok=True)
            removed += 1
    return removed


def main(argv: Optional[list] = None) -> None:
    prune_old_briefs()
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--date", type=date.fromisoformat)
    parser.add_argument("--voice-backend", choices=list(DEFAULTS), default=os.environ.get("BRIEF_VOICE_BACKEND", "kokoro"))
    parser.add_argument("--voice", default=os.environ.get("BRIEF_VOICE"))
    parser.add_argument("--verify-asr", action="store_true")
    parser.add_argument("--script-only", action="store_true")
    parser.add_argument("--no-fallback", action="store_true", help="fail instead of using the Mac voice if Kokoro or Nano fails")
    args = parser.parse_args(argv)
    day, markdown = latest_briefing(args.date)
    text = script_from_briefing(markdown, day)
    if args.script_only:
        print(text)
        return
    try:
        record = make(text, day, args.voice_backend, args.voice, args.verify_asr)
    except Exception as exc:  # noqa: BLE001
        if args.voice_backend == "say" or args.no_fallback:
            raise
        print(f"Warning: {args.voice_backend} failed ({exc}); using the Mac voice instead.", file=sys.stderr)
        record = make(text, day, "say" if sys.platform == "darwin" else "espeak-ng", None, args.verify_asr)
        record["fallback_reason"] = str(exc)[:300]
        (OUT_DIR / f"{day.isoformat()}.json").write_text(json.dumps(record, indent=1))
    print(f"Audio brief for {day}: {record['seconds']}s, {record['chunks']} chunks, voice {record['voice']} "
          f"({record['backend']}). {'; '.join(record['checks'])}.")


if __name__ == "__main__":
    main()
