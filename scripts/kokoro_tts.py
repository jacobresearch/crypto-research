"""Renders text chunks with Kokoro (run by market-terminal/app/public_audio.py inside .venv-kokoro).

stdin: a JSON list of strings. Writes <out>/raw000.wav, raw001.wav, ... one per chunk.
"""
import argparse
import json
import os
import sys

import soundfile as sf
from kokoro_onnx import Kokoro


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--models", required=True)
    p.add_argument("--voice", default="bm_george")
    p.add_argument("--speed", type=float, default=1.0)
    a = p.parse_args()
    texts = json.load(sys.stdin)
    k = Kokoro(os.path.join(a.models, "kokoro-v1.0.onnx"), os.path.join(a.models, "voices-v1.0.bin"))
    for n, text in enumerate(texts):
        samples, rate = k.create(text, voice=a.voice, speed=a.speed, lang="en-gb")
        sf.write(os.path.join(a.out, f"raw{n:03d}.wav"), samples, rate, subtype="PCM_16")


if __name__ == "__main__":
    main()
