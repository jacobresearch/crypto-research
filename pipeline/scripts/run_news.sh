#!/bin/zsh
# News, then newsletters, then sector tags for everything new. Run by launchd (net.jacobjoseph.news) at 03:00 and 15:00;
# safe to run by hand. Each run is recorded in agent_runs on its own.
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1
# Codex before Claude for summaries, to save the Claude weekly allowance (app/llm.py, CODEX_FIRST).
# Delete this line to go back to Claude first.
export LLM_CODEX_FIRST=1  # so the log shows progress as it happens
echo "=== $(date '+%Y-%m-%d %H:%M:%S') news ==="
./venv/bin/python -m app.run app.news
news=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') newsletters ==="
./venv/bin/python -m app.run app.newsletters
letters=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') sector tags ==="
./venv/bin/python -m app.run app.tagging  # local model; a failure here never fails the run
echo "=== $(date '+%Y-%m-%d %H:%M:%S') social drafts for approved pieces ==="
./venv/bin/python -m app.run app.distribution
social=$?
# Fail if any failed, so launchd's record shows it.
[ $news -eq 0 ] && [ $letters -eq 0 ] && [ $social -eq 0 ]
