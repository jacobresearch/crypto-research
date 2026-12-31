#!/bin/zsh
# The Chief Research Agent's weekly memo. Run by launchd (net.jacobjoseph.research)
# on Sundays; safe to run by hand. Private: shown in the terminal's Research page.
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1
echo "=== $(date '+%Y-%m-%d %H:%M:%S') ==="
exec ./venv/bin/python -m app.run app.research
