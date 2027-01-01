#!/bin/zsh
# Copies the launchd schedules named below (or all given as arguments) to
# ~/Library/LaunchAgents and reloads them, so a changed time takes effect. Safe to run
# again. The terminal is restarted too, which picks up new terminal pages.
#
# Morning order (London time): 00:10/03:10 podcasts, 02:30 corporate (filings, decks,
# SEC financials, knowledge base), 03:00 news, 04:00 GitHub daily data update,
# 04:30 reports, 05:45 daily brief (ready on the terminal by about 06:00),
# 06:15 drafting on weekdays.
cd "$(dirname "$0")" || exit 1
uid=$(id -u)
if (( $# )); then labels=("$@"); else labels=(corporate reports briefing drafting terminal); fi
for name in $labels; do
  label=net.jacobjoseph.$name
  plist=$label.plist
  cp "$plist" "$HOME/Library/LaunchAgents/$plist"
  launchctl bootout "gui/$uid/$label" 2>/dev/null
  launchctl bootstrap "gui/$uid" "$HOME/Library/LaunchAgents/$plist" && echo "loaded $label"
done
