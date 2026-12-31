#!/bin/zsh
# Finds, transcribes and summarises new podcast episodes. Run by launchd
# (net.jacobjoseph.podcasts) every three hours; safe to run by hand.
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1  # so the log shows progress as it happens
echo "=== $(date '+%Y-%m-%d %H:%M:%S') ==="
exec ./venv/bin/python -m app.run app.podcasts
