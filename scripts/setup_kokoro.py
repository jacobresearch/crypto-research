"""One-time setup for the public audio brief's voice: Kokoro-82M (Apache 2.0) via kokoro-onnx (MIT).

    python3 scripts/setup_kokoro.py

Creates .venv-kokoro with kokoro-onnx and soundfile, and downloads the model and voices
(about 350 MB) from the kokoro-onnx GitHub releases into state/kokoro. Safe to re-run.

Why not the Mac's Daniel voice: Apple's licence allows the system voices only for personal,
non-commercial use and forbids publishing or public sharing of them, so Daniel stays private
(the terminal's audio brief). Kokoro's licence allows publishing; it has British voices.
"""
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv-kokoro"
MODELS = ROOT / "state/kokoro"
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro-v1.0.onnx": 300_000_000, "voices-v1.0.bin": 25_000_000}


def main() -> None:
    if not (VENV / "bin/python").exists():
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    subprocess.run([str(VENV / "bin/pip"), "install", "-q", "--upgrade", "kokoro-onnx", "soundfile"], check=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    for name, minimum in FILES.items():
        path = MODELS / name
        if path.exists() and path.stat().st_size >= minimum:
            continue
        print(f"downloading {name} ...", flush=True)
        tmp = path.with_suffix(".part")
        urllib.request.urlretrieve(BASE + name, tmp)
        if tmp.stat().st_size < minimum:
            raise SystemExit(f"{name} looks incomplete ({tmp.stat().st_size} bytes)")
        tmp.rename(path)
    print("Kokoro ready:", VENV, MODELS)


if __name__ == "__main__":
    main()
