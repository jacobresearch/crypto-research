#!/bin/zsh
# Archives new SEC filings, then extracts guidance from new earnings releases.
# Run by launchd (net.jacobjoseph.corporate) each morning; safe to run by hand.
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1  # so the log shows progress as it happens
echo "=== $(date '+%Y-%m-%d %H:%M:%S') filings ==="
./venv/bin/python -m app.run app.filings
filed=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') guidance ==="
./venv/bin/python -m app.run app.guidance
guided=$?
[ $filed -eq 0 ] && [ $guided -eq 0 ]
