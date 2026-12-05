#!/usr/bin/env bash
# The pilot's private access: Tailscale inside WSL, signed in with the client's Microsoft account, publishing the app's
# loopback address over HTTPS to the client's tailnet only (ARCHITECTURE 18.1, 18.3; OPERATIONS 17 C4).
# Run as root in WSL, after install.sh. Never uses Funnel: the app is not on the public internet.
#   ./tailscale-setup.sh            installs (if needed), signs in, publishes, checks
#   ./tailscale-setup.sh --check    only checks (changes nothing)
#   ./tailscale-setup.sh --support-ssh on|off   opens or closes Tailscale's SSH door for the owner's support (OPERATIONS 18);
#                                    who may use it, as which user and until when is the tailnet's access policy
set -euo pipefail
say() { echo "$*"; }
die() { echo "STOP: $*" >&2; exit 1; }
MODE=${1:-setup}
[ "$MODE" = setup ] || [ "$MODE" = --check ] || [ "$MODE" = --support-ssh ] || die "usage: tailscale-setup.sh [--check | --support-ssh on|off]"
if [ "$MODE" = --support-ssh ]; then
  [ "$(id -u)" = 0 ] || die "run as root (sudo)"
  case "${2:-}" in
    on) tailscale set --ssh=true; say "Tailscale SSH is on. Only what the tailnet's access policy allows can use it: check the policy's ssh rule (docs/TAILSCALE.md)." ;;
    off) tailscale set --ssh=false; say "Tailscale SSH is off." ;;
    *) die "usage: tailscale-setup.sh --support-ssh on|off" ;;
  esac
  exit 0
fi
[ "$(id -u)" = 0 ] || die "run as root (sudo)"
APP_ENV=/opt/po-dashboard/app.env
[ -f "$APP_ENV" ] || die "run install.sh first ($APP_ENV is missing)"
EXPECTED=$(sed -n 's/^PO_DASHBOARD_ALLOWED_HOSTS=//p' "$APP_ENV" | head -1)

if [ "$MODE" = setup ]; then
  if ! command -v tailscale >/dev/null; then
    . /etc/os-release; [ "$ID" = ubuntu ] || die "this script knows Ubuntu only"
    say "installing Tailscale from its own apt repository ($VERSION_CODENAME)"
    curl -fsSL "https://pkgs.tailscale.com/stable/ubuntu/$VERSION_CODENAME.noarmor.gpg" -o /usr/share/keyrings/tailscale-archive-keyring.gpg
    curl -fsSL "https://pkgs.tailscale.com/stable/ubuntu/$VERSION_CODENAME.tailscale-keyring.list" -o /etc/apt/sources.list.d/tailscale.list
    apt-get update -qq && apt-get install -y -qq tailscale
  fi
  systemctl enable --now tailscaled
  state=$(tailscale status --json 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin).get("BackendState",""))' || true)
  if [ "$state" != Running ]; then
    say "Sign in with the client's Microsoft account when the address below opens (copy it into a browser on any device):"
    tailscale up --hostname=po-dashboard --ssh=false --accept-routes=false --accept-dns=false
  fi
  # HTTPS on the tailnet name, to the app's loopback address; background, remembered across restarts
  tailscale serve --bg --https=443 http://127.0.0.1:8000
fi

fail=0
check() { if [ "$2" = ok ]; then say "PASS  $1"; else say "FAIL  $1  $3"; fail=$((fail + 1)); fi; }
state=$(tailscale status --json | python3 -c 'import json,sys; print(json.load(sys.stdin).get("BackendState",""))')
check "Tailscale is connected" "$([ "$state" = Running ] && echo ok || echo no)" "(state: $state)"
name=$(tailscale status --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["Self"]["DNSName"].rstrip("."))')
say "The app's name on the tailnet: $name"
check "the name matches PO_DASHBOARD_ALLOWED_HOSTS ($EXPECTED)" "$([ "$name" = "$EXPECTED" ] && echo ok || echo no)" \
  "(change --host in install.sh to $name and run it again, or the app will refuse every request)"
serve=$(tailscale serve status 2>&1 || true)
check "the app is published to the tailnet" "$(case "$serve" in *"127.0.0.1:8000"*) echo ok ;; *) echo no ;; esac)" "$serve"
funnel=$(tailscale funnel status 2>&1 || true)
check "Funnel is off" "$(case "$funnel" in *"Funnel on"*|*"(Funnel"*) echo no ;; *) echo ok ;; esac)" "$funnel"
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "https://$name/health" || true)
check "https://$name/health answers 200 from this machine" "$([ "$code" = 200 ] && echo ok || echo no)" "(got $code)"
[ "$fail" = 0 ] && say "All passed. Now open it from a laptop on the tailnet, and confirm it does NOT open from a phone off the tailnet (OPERATIONS 17 C4)." || die "$fail check(s) failed"
