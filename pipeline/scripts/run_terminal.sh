#!/bin/zsh
# Serves the private research terminal on this Mac's Tailscale address only.
# Run by launchd (net.jacobjoseph.terminal), which restarts it if it stops.
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1
ip=$(/Applications/Tailscale.app/Contents/MacOS/Tailscale ip -4 2>/dev/null | head -1)
if [[ -z "$ip" ]]; then
  echo "Tailscale is not connected; not starting, so the terminal is never exposed elsewhere."
  sleep 60
  exit 1
fi
echo "=== $(date '+%Y-%m-%d %H:%M:%S') serving on http://$ip:8787 ==="
exec ./venv/bin/uvicorn app.terminal:app --host "$ip" --port 8787 --no-server-header
