#!/bin/zsh
# Copies the launchd schedules named below (or all given as arguments) to
# ~/Library/LaunchAgents and reloads them, so a changed time takes effect. Safe to run
# again. The terminal is restarted too, which picks up new terminal pages.
#
# Overnight order (London time), all done by about 05:00: 22:00 company writer then backfill
# (to 02:15), 00:10/03:10 podcasts, 00:30 UTC GitHub daily data update, 01:00 corporate (filings,
# decks, SEC financials, knowledge base), 02:30 news, 03:00 reports, 03:15 house views (news,
# reports and house views again every 6 hours: 08:30/09:00/09:15, 14:30/15:00/15:15, 20:30/21:00/21:15), 04:00 daily
# brief (published, then the audio brief, by about 04:15), 04:30 drafting on weekdays.
cd "$(dirname "$0")" || exit 1
uid=$(id -u)
if (( $# )); then labels=("$@"); else labels=(corporate news reports briefing drafting house-views terminal backfill); fi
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
