#!/usr/bin/env bash
# The owner's look at the pilot, from home, over the tailnet (GL-5, ARCHITECTURE 18.12, OPERATIONS 18). Read-only: it asks
# for the three fixed things support.sh gives (status, a support bundle) and the app's public /health, and prints what
# needs a look. Exit code 0 if nothing is red, 1 if something is, 2 if the PC could not be reached.
#   scripts/pilot_watch.sh <the app's tailnet name>          e.g. po-dashboard.tail1234.ts.net
# PO_WATCH_NOTIFY=1 shows a macOS notification when something is red or the PC cannot be reached.
# Run it every few hours with launchd or cron if you like; with no access (OPERATIONS 18) it simply reports "not reached".
set -uo pipefail
cd "$(dirname "$0")/.."
HOST=${1:?usage: pilot_watch.sh TAILNET-NAME}
[[ "$HOST" =~ ^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$ ]] || { echo "That is not a host name."; exit 2; }
SSH=${PO_WATCH_SSH:-ssh}   # a test replaces this with a stub
CURL=${PO_WATCH_CURL:-curl}
NOTIFY=${PO_WATCH_NOTIFY:-0}
JUDGE=${PO_WATCH_JUDGE:-"uv run --quiet po-dashboard support-judge"}
say() { echo "$*"; }
alarm() { say "$1"; [ "$NOTIFY" = 1 ] && osascript -e "display notification \"$1\" with title \"PO Dashboard pilot\"" >/dev/null 2>&1; true; }
remote() { $SSH -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=10 "po-support@$HOST" sudo /opt/po-dashboard/support.sh "$1"; }

say "== $(date '+%Y-%m-%d %H:%M') $HOST"
code=$($CURL -s -o /dev/null -w '%{http_code}' --max-time 15 "https://$HOST/health" || true)
[ "$code" = 200 ] && say "OK    the app answers /health" || say "RED   the app's /health gave '$code' (is the PC on, and Tailscale up?)"

status=$(remote status 2>&1) || { alarm "NOT REACHED: could not run support.sh status on $HOST. Is support access on (OPERATIONS 18)? Is the PC on?"; exit 2; }
echo "$status" | grep -q "healthy" && say "OK    containers: $(echo "$status" | grep -c healthy) healthy" || say "RED   no healthy container in: $status"
echo "$status" | grep -qiE "unhealthy|exited|restarting" && say "RED   a container is not well: $(echo "$status" | grep -iE 'unhealthy|exited|restarting' | head -2)"

bundle=$(remote bundle 2>/dev/null) || { alarm "NOT REACHED: the support bundle could not be made on $HOST"; exit 2; }
verdict=$(echo "$bundle" | $JUDGE); rc=$?
echo "$verdict"
if [ "$rc" != 0 ] || [ "$code" != 200 ]; then alarm "RED on $HOST: $(echo "$verdict" | grep -m2 '^RED' | cut -c1-120 | tr '\n' ';')"; exit 1; fi
exit 0
