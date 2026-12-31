#!/bin/zsh
# Fetches, stores, scores and alerts on news. Run by launchd (net.jacobjoseph.news)
# every two hours; safe to run by hand. The run is recorded in agent_runs.
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1  # so the log shows progress as it happens
echo "=== $(date '+%Y-%m-%d %H:%M:%S') ==="
exec ./venv/bin/python -m app.run app.news
