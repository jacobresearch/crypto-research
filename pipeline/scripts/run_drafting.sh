#!/bin/zsh
# Drafts the weekly newsletter (Mondays) or an article (Tuesdays and Thursdays)
# into the terminal's queue. Run by launchd (net.jacobjoseph.drafting).
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1
echo "=== $(date '+%Y-%m-%d %H:%M:%S') ==="
./venv/bin/python -m app.run app.drafting
drafted=$?
# Podcast script (Fridays), monthly report (first Monday), chart ideas (Wednesdays).
./venv/bin/python -m app.run app.production
produced=$?
[ $drafted -eq 0 ] && [ $produced -eq 0 ]
