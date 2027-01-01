#!/bin/zsh
# Archives new SEC filings, extracts guidance from new earnings releases, then reads
# new investor presentations dropped into market-terminal/data/investor_pdfs/.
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
echo "=== $(date '+%Y-%m-%d %H:%M:%S') investor decks ==="
./venv/bin/python -m app.run app.decks
decked=$?
[ $filed -eq 0 ] && [ $guided -eq 0 ] && [ $decked -eq 0 ]
