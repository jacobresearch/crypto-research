"""Chatterbox Nano worker: reads a JSON list of text chunks on stdin and writes raw000.wav,
raw001.wav, ... to --out. Runs inside .venv-nano (Python 3.11), never the terminal's own venv.

Offline: the model files come from NANO_MODELS (state/chatterbox-nano by default), where
setup_nano.py put them, and are checked against the checksums it recorded before use.
The voice is Chatterbox Nano's built-in one (chatterbox-nano-default-native-v1) at its native
tempo, with no speed filter, unless NANO_VOICE_PROMPT names a reference clip.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path


def verify(models: Path) -> None:
    lock = models / "checksums.json"
    if not lock.exists():
        sys.exit(f"No checksums at {lock}: run scripts/setup_nano.py")
    for rel, digest in json.loads(lock.read_text())["files"].items():
        path = models / rel
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        if h.hexdigest() != digest:
            sys.exit(f"Checksum mismatch for {rel}: re-run scripts/setup_nano.py")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()
    models = Path(os.environ.get("NANO_MODELS", Path(__file__).resolve().parents[1] / "state/chatterbox-nano"))
    verify(models)
    os.environ.setdefault("HF_HOME", str(models / "hf"))
    os.environ["HF_HUB_OFFLINE"] = "1"

    import torch
    import torchaudio as ta
    from chatterbox.tts_turbo import ChatterboxTurboTTS

    torch.set_num_threads(args.threads)
    model = ChatterboxTurboTTS.from_pretrained(device="cpu", nano=True)
    prompt = os.environ.get("NANO_VOICE_PROMPT") or None
    texts = json.loads(sys.stdin.read())
    out = Path(args.out)
    for n, text in enumerate(texts):
        wav = model.generate(text, audio_prompt_path=prompt) if prompt else model.generate(text)
        ta.save(str(out / f"raw{n:03d}.wav"), wav, model.sr)
        print(f"chunk {n + 1}/{len(texts)}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
