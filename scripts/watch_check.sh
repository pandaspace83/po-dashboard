#!/usr/bin/env bash
# Checks scripts/pilot_watch.sh with a pretend ssh, a pretend curl and canned bundles (GL-5, TC-OPS-20). No network.
set -euo pipefail
cd "$(dirname "$0")/.."
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
fail() { echo "FAIL: $1"; exit 1; }
good='{"app_version":"0.0.1","made_at":"t","profile":"pilot","daily_token_limit":1000,"tokens_today":10,"mailboxes":[{"state":"connected","minutes_since_success":2,"failures":0}],"reader_sandbox":true,"backup":{"configured":true,"hours_since_success":3},"disk":{"free_percent":50},"failed_last_24h":0,"extractions":{},"banner":[]}'
bad=${good/\"reader_sandbox\":true/\"reader_sandbox\":false}
cat > "$T/ssh" <<STUB
#!/bin/sh
case "\$*" in *" status") [ -n "\$STUB_DOWN" ] && exit 255; echo "app running healthy"; echo "reader running healthy" ;;
              *" bundle") cat "\$STUB_BUNDLE" ;; esac
STUB
printf '#!/bin/sh\necho "${STUB_CODE:-200}"\n' > "$T/curl"; chmod +x "$T/ssh" "$T/curl"
echo "$good" > "$T/good.json"; echo "$bad" > "$T/bad.json"
run() { PO_WATCH_SSH="$T/ssh" PO_WATCH_CURL="$T/curl" "$@" scripts/pilot_watch.sh po-dashboard.tail1234.ts.net; }
STUB_BUNDLE="$T/good.json" run env >"$T/out" 2>&1 && grep -q "OK    the app answers" "$T/out" && echo "ok: a healthy pilot exits 0" || { cat "$T/out"; fail "healthy"; }
set +e
STUB_BUNDLE="$T/bad.json" run env >"$T/out" 2>&1; [ $? = 1 ] && grep -q "RED   the safe reader" "$T/out" && echo "ok: a red finding exits 1 and says why" || { cat "$T/out"; fail "red"; }
STUB_BUNDLE="$T/good.json" STUB_CODE=502 run env >"$T/out" 2>&1; [ $? = 1 ] && grep -q "gave '502'" "$T/out" && echo "ok: a failing /health exits 1" || { cat "$T/out"; fail "health"; }
STUB_BUNDLE="$T/good.json" STUB_DOWN=1 run env >"$T/out" 2>&1; [ $? = 2 ] && grep -q "NOT REACHED" "$T/out" && echo "ok: an unreachable PC exits 2 and says so" || { cat "$T/out"; fail "unreached"; }
PO_WATCH_SSH="$T/ssh" PO_WATCH_CURL="$T/curl" scripts/pilot_watch.sh 'bad host;id' >"$T/out" 2>&1; [ $? = 2 ] && echo "ok: a host name with shell characters is refused" || fail "host"
echo "All watch checks passed."
