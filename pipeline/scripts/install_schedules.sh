#!/bin/zsh
# Copies the launchd schedules named below (or all given as arguments) to
# ~/Library/LaunchAgents and reloads them, so a changed time takes effect. Safe to run
# again. The terminal is restarted too, which picks up new terminal pages.
#
# Morning order (London time): 00:10/03:10 podcasts, 02:30 corporate (filings, decks,
# SEC financials, knowledge base), 03:00 news, 04:00 GitHub daily data update,
# 04:30 reports, 05:00 house views (terminal only), 05:45 daily brief (ready on the terminal by about 06:00),
# 06:15 drafting on weekdays. 22:00 backfill of older podcasts, posts and reports (to 02:00).
cd "$(dirname "$0")" || exit 1
uid=$(id -u)
if (( $# )); then labels=("$@"); else labels=(corporate reports briefing drafting house-views terminal backfill); fi
failed=0
for name in $labels; do
  label=net.jacobjoseph.$name
  plist=$label.plist
  cp "$plist" "$HOME/Library/LaunchAgents/$plist" || { failed=1; continue; }
  launchctl bootout "gui/$uid/$label" 2>/dev/null
  # bootout returns before a running job (the terminal) has finished closing, and
  # loading it again fails until then: wait for it to go, then try a few times.
  for i in {1..30}; do
    launchctl print "gui/$uid/$label" >/dev/null 2>&1 || break
    sleep 1
  done
  loaded=0
  for i in {1..5}; do
    if launchctl bootstrap "gui/$uid" "$HOME/Library/LaunchAgents/$plist" 2>/dev/null; then loaded=1; break; fi
    sleep 2
  done
  if (( loaded )); then echo "loaded $label"; else echo "FAILED to load $label" >&2; failed=1; fi
done
exit $failed
