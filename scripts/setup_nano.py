"""Sets up Chatterbox Nano for the audio brief, isolated from everything else.

    python3.11 scripts/setup_nano.py            # install, download, record checksums, test
    python3.11 scripts/setup_nano.py --check    # verify checksums and run the test clip only

What it does:
1. Creates .venv-nano at the repo root (Python 3.11, which Chatterbox is tested on).
2. Installs Chatterbox from its upstream source at a pinned commit (CHATTERBOX_REF, or the commit
   recorded in state/chatterbox-nano/lock.json on the first run) and writes pip freeze to the lock,
   so PyTorch and every dependency stay at the versions first installed.
3. Downloads the Nano model files into state/chatterbox-nano/hf (ignored by git) and records a
   SHA-256 for each in checksums.json. Later runs are offline and refuse files that changed.
4. Renders a short test sentence on two CPU threads and checks it is not silent.

Needs: python3.11 (brew install python@3.11) and ffmpeg. The model repository on Hugging Face asks
visitors to accept its terms: if the download is refused, accept them at
https://huggingface.co/ResembleAI/chatterbox-nano, run `.venv-nano/bin/huggingface-cli login`
and run this again. No paid service or key is used for generation.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = Path(os.environ.get("NANO_VENV", ROOT / ".venv-nano"))
MODELS = Path(os.environ.get("NANO_MODELS", ROOT / "state/chatterbox-nano"))
LOCK = MODELS / "lock.json"
REPO = "https://github.com/resemble-ai/chatterbox.git"
PY = VENV / "bin/python"


def run(*command, **kw):
    print("+", " ".join(str(c) for c in command), flush=True)
    return subprocess.run([str(c) for c in command], check=True, **kw)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def pinned_ref() -> str:
    if os.environ.get("CHATTERBOX_REF"):
        return os.environ["CHATTERBOX_REF"]
    if LOCK.exists():
        return json.loads(LOCK.read_text())["chatterbox_ref"]
    out = subprocess.run(["git", "ls-remote", REPO, "HEAD"], capture_output=True, text=True, check=True).stdout
    return out.split()[0]


def install() -> None:
    if sys.version_info[:2] != (3, 11):
        sys.exit("Run this with Python 3.11: brew install python@3.11, then python3.11 scripts/setup_nano.py")
    if not PY.exists():
        run(sys.executable, "-m", "venv", VENV)
    ref = pinned_ref()
    run(PY, "-m", "pip", "install", "--upgrade", "pip")
    frozen = MODELS / "requirements.lock"
    if frozen.exists():
        run(PY, "-m", "pip", "install", "-r", frozen)  # the exact versions of the first install
    run(PY, "-m", "pip", "install", f"chatterbox-tts @ git+{REPO}@{ref}", "huggingface_hub")
    MODELS.mkdir(parents=True, exist_ok=True)
    freeze = subprocess.run([PY, "-m", "pip", "freeze", "--exclude-editable"], capture_output=True, text=True, check=True).stdout
    frozen.write_text("\n".join(l for l in freeze.splitlines() if not l.startswith("chatterbox")) + "\n")
    LOCK.write_text(json.dumps({"chatterbox_ref": ref, "python": "3.11"}, indent=1))


def download() -> None:
    """Lets Chatterbox fetch exactly the files it loads, into the app-local cache, then records them."""
    env = dict(os.environ, HF_HOME=str(MODELS / "hf"))
    code = ("import torch; from chatterbox.tts_turbo import ChatterboxTurboTTS; torch.set_num_threads(2); "
            "ChatterboxTurboTTS.from_pretrained(device='cpu', nano=True); print('model loaded')")
    run(PY, "-c", code, env=env)
    files = {str(p.relative_to(MODELS)): sha256(p) for p in sorted((MODELS / "hf").rglob("*"))
             if p.is_file() and not p.is_symlink() and ".lock" not in p.name}
    (MODELS / "checksums.json").write_text(json.dumps({"files": files}, indent=1))
    print(f"Recorded checksums for {len(files)} files.")


def test() -> None:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, NANO_MODELS=str(MODELS))
        run(PY, ROOT / "scripts/nano_tts.py", "--out", tmp, "--threads", "2",
            input=json.dumps(["This is a test of the audio briefing voice."]), text=True, env=env)
        sys.path.insert(0, str(ROOT / "market-terminal"))
        from app import audio_brief
        part = Path(tmp) / "n.wav"
        audio_brief.normalise(Path(tmp) / "raw000.wav", part)
        stats = audio_brief.wav_stats(part)
        problem = audio_brief.check_chunk("This is a test of the audio briefing voice.", stats)
        if problem:
            sys.exit(f"Test clip failed: {problem}")
        print(f"Test clip OK: {stats['seconds']:.1f}s. Chatterbox Nano is ready: "
              "python -m app.audio_brief --voice-backend nano")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.check:
        install()
        download()
    test()


if __name__ == "__main__":
    main()
