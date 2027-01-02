#!/bin/zsh
# Works through older podcasts, newsletter posts and reports (app.backfill), newest first.
# Run by launchd (net.jacobjoseph.backfill) at 22:00 for up to four hours, so it is done
# before the 02:30 corporate run; safe to run by hand.
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1
# Codex before Claude for summaries, to save the Claude weekly allowance (app/llm.py, CODEX_FIRST).
# Delete this line to go back to Claude first.
export LLM_CODEX_FIRST=1
echo "=== $(date '+%Y-%m-%d %H:%M:%S') ==="
# Company analyses and sector profiles drafted by Gemini (or Codex) onto the company-drafts
# branch, for Claude to check and publish. Never Claude; never blocks the backfill.
./venv/bin/python -m app.company_writer || true
./venv/bin/python -m app.run app.backfill --days 90 --minutes 240
filled=$?
# Sector tags for what the backfill found (local model, quick).
./venv/bin/python -m app.run app.tagging
exit $filled
