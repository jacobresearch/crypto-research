#!/bin/zsh
# Works through older podcasts, newsletter posts and reports (app.backfill), newest first.
# Run by launchd (net.jacobjoseph.backfill) at 22:00 for up to four hours, so it is done
# before the 02:30 corporate run; safe to run by hand.
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1
echo "=== $(date '+%Y-%m-%d %H:%M:%S') ==="
exec ./venv/bin/python -m app.run app.backfill --days 90 --minutes 240
