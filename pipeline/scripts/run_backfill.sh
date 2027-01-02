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
# Everything overnight finishes by 05:00: the writer starts no new draft after 2 hours, and the
# backfill stops at 02:15 (at least 30 minutes), before the 04:00 briefing's inputs.
# Mondays: the weekly check of the website's bank charter tracker (Antigravity searches, then Codex,
# then Claude); changes go to the company-drafts branch for Tuesday's Claude review.
[ "$(date +%u)" = 1 ] && { ./venv/bin/python -m app.run app.charter_check || true; }
./venv/bin/python -m app.company_writer --minutes 120 || true
# Approved chart ideas, built by Codex on chart/<id> branches for Claude's review (at most 2 a night).
./venv/bin/python -m app.chart_builder || true
left=$(( ( $(date -j -v2H -v15M -v0S +%s 2>/dev/null || date -d "02:15" +%s) - $(date +%s) ) / 60 ))
if (( left < 0 )); then
  (( $(date +%H) >= 12 )) && left=$(( left + 1440 )) || left=30   # evening: 02:15 is tomorrow
fi
(( left > 240 )) && left=240
(( left < 30 )) && left=30
./venv/bin/python -m app.run app.backfill --days 90 --minutes $left
filled=$?
# Sector tags for what the backfill found (local model, quick).
./venv/bin/python -m app.run app.tagging
exit $filled
