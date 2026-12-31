"""Transcribes one audio file with Whisper on the Mac's GPU.

    pipeline/.venv/bin/python -I pipeline/scripts/transcribe.py AUDIO OUT.json [--prompt TEXT]

Writes {"text": ..., "segments": [{"start", "end", "text"}], "model": ...} to
OUT.json. --prompt gives Whisper the show's name and publisher, which helps it
spell names. Runs in pipeline/.venv, which holds mlx-whisper; app.podcasts calls
it as a separate process.
"""
import argparse
import json
import os
from pathlib import Path

MODEL = "mlx-community/whisper-large-v3-turbo"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio")
    parser.add_argument("out")
    parser.add_argument("--prompt", default="")
    args = parser.parse_args()

    # Whisper reads audio through ffmpeg; launchd starts jobs with a bare PATH.
    os.environ["PATH"] = f"{Path.home() / '.local/bin'}:{os.environ.get('PATH', '/usr/bin:/bin')}"
    import mlx_whisper

    result = mlx_whisper.transcribe(
        args.audio,
        path_or_hf_repo=MODEL,
        initial_prompt=args.prompt or None,
        # Stops one misheard passage from repeating through the rest of the episode.
        condition_on_previous_text=False,
    )
    segments = [{"start": round(s["start"], 1), "end": round(s["end"], 1), "text": s["text"].strip()}
                for s in result["segments"]]
    out = Path(args.out)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps({"text": result["text"].strip(), "segments": segments, "model": MODEL}))
    tmp.rename(out)


if __name__ == "__main__":
    main()
