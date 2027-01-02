#!/bin/zsh
# Builds the daily briefing. Run by launchd (net.jacobjoseph.briefing) each morning;
# safe to run by hand. The run is recorded in agent_runs.
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1  # so the log shows progress as it happens
echo "=== $(date '+%Y-%m-%d %H:%M:%S') ==="
# The X digest: import any new digest the Grok bot wrote to Notion (every 3 days, at 02:00),
# so the briefing's private "From X" section has it. A failure here never stops the briefing.
./venv/bin/python -m app.x_digest || true
./venv/bin/python -m app.run app.briefing
briefed=$?
# The audio brief: the same briefing read aloud for the terminal (British voice by default;
# the Kokoro voice George by default, the Mac voice Daniel if Kokoro fails). A failure here never fails the briefing.
[ $briefed -eq 0 ] && ./venv/bin/python -m app.run app.audio_brief
# The public audio brief: any recently published briefing without audio is read aloud for the
# website (Kokoro voice; app.publish also starts this right after a briefing is published).
./venv/bin/python -m app.public_audio --missing --commit || true
# The library export: every summary in one file (market-terminal/data/library/) for Claude to
# search when Jacob asks questions from his own podcasts, newsletters, house views and reports.
./venv/bin/python -m app.library_export || true
exit $briefed
