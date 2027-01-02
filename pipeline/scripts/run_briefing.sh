#!/bin/zsh
# Builds the daily briefing. Run by launchd (net.jacobjoseph.briefing) each morning;
# safe to run by hand. The run is recorded in agent_runs.
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1  # so the log shows progress as it happens
echo "=== $(date '+%Y-%m-%d %H:%M:%S') ==="
./venv/bin/python -m app.run app.briefing
briefed=$?
# The audio brief: the same briefing read aloud for the terminal (British voice by default;
# BRIEF_VOICE_BACKEND=nano once scripts/setup_nano.py has run). A failure here never fails the briefing.
[ $briefed -eq 0 ] && ./venv/bin/python -m app.run app.audio_brief
exit $briefed
