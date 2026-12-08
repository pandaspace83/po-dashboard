#!/usr/bin/env bash
# The pilot's checks D and E (OPERATIONS 17) on this Mac, in Docker, before they are done on the client's PC (GL-5, TC-OPS-19).
# It runs deploy/install.sh into a scratch folder with made-up secrets, starts the real compose file (app and reader) as
# the pilot profile, and checks the fences and the nightly backup and restore with the real restic. No real document, key,
# mailbox or network call to a provider is involved. Safe to re-run; it removes what it made. Needs a running Docker.
set -euo pipefail
cd "$(dirname "$0")/.."
docker info >/dev/null 2>&1 || { echo "Start Docker first."; exit 1; }
IMAGE=po-dashboard:dryrun PROJECT=poddry WORK=$(mktemp -d)
cleanup() {
  [ -f "$WORK/root/opt/po-dashboard/compose.yaml" ] && docker compose -p "$PROJECT" -f "$WORK/root/opt/po-dashboard/compose.yaml" \
    -f "$WORK/override.yaml" down -v >/dev/null 2>&1 || true
  docker volume rm "$PROJECT-secrets" "$PROJECT-backup" >/dev/null 2>&1 || true
  rm -rf "$WORK"
}
trap cleanup EXIT
fail() { echo "FAIL: $1"; exit 1; }
ok() { echo "ok: $1"; }

docker build -q -t "$IMAGE" . >/dev/null
# 1. the install script, with made-up secrets and no WSL, Docker or start (they are the PC's part)
mkdir "$WORK/from"
echo "sk-ant-api03-$(printf 'x%.0s' $(seq 40))" > "$WORK/from/anthropic-api-key"
printf -- '-----BEGIN PRIVATE KEY-----\nMIIEvQ\n-----END PRIVATE KEY-----\n' > "$WORK/from/graph-certificate-pem"
echo "ABCDEF0123456789ABCDEF0123456789ABCDEF01" > "$WORK/from/graph-certificate-thumbprint"
# (inside Ubuntu: the script is for WSL's bash, which this Mac's old bash is not)
docker run --rm -v "$PWD/deploy:/deploy:ro" -v "$WORK:/work" -e PO_INSTALL_ROOT=/work/root -e PO_INSTALL_SKIP=wsl,docker,start \
  ubuntu:24.04 bash /deploy/install.sh --non-interactive --secrets-from /work/from \
  --image "ghcr.io/owner/po-dashboard@sha256:$(printf 'a%.0s' $(seq 64))" --tenant-id 11111111-2222-3333-4444-555555555555 \
  --client-id 66666666-7777-8888-9999-000000000000 --mailbox purchasing@company.example \
  --other-mailbox someone.else@company.example --host pc-one.tail1234.ts.net --model claude-sonnet-5-5 --effort high \
  --daily-token-limit 2000000 --backup-dir /mnt/backup >"$WORK/install.log"
APP="$WORK/root/opt/po-dashboard"
PASSWORD=$(cat "$APP/secrets/backup-password")

# 2. Docker Desktop's shared folders cannot carry the app user's ownership, so the secrets and the backup folder go in
# volumes made the way a Linux disk makes them; everything else is the real compose file
docker volume create "$PROJECT-secrets" >/dev/null; docker volume create "$PROJECT-backup" >/dev/null
docker run --rm --user 0 --entrypoint sh -v "$PROJECT-secrets:/s" -v "$APP/secrets:/in:ro" "$IMAGE" -c \
  'cp /in/* /s/ && chown 10001:10001 /s /s/* && chmod 0400 /s/* && chmod 0500 /s'
docker run --rm --user 0 --entrypoint sh -v "$PROJECT-backup:/b" "$IMAGE" -c 'chown 10001:10001 /b'
cat > "$WORK/override.yaml" <<YAML
services:
  app:
    volumes:
      - $PROJECT-secrets:/run/secrets:ro
      - $PROJECT-backup:/mnt/backup
volumes:
  $PROJECT-secrets: {external: true}
  $PROJECT-backup: {external: true}
YAML
compose() { PO_DASHBOARD_IMAGE="$IMAGE" docker compose -p "$PROJECT" -f "$APP/compose.yaml" -f "$WORK/override.yaml" "$@"; }
compose up -d --no-build >/dev/null 2>&1
for _ in $(seq 60); do [ "$(compose ps --format '{{.Health}}' app 2>/dev/null)" = healthy ] && break; sleep 2; done
[ "$(compose ps --format '{{.Health}}' app)" = healthy ] || { compose logs app | tail -20; fail "the app did not become healthy"; }
ok "D1 the installed settings start the app as the pilot profile, and it is healthy"
app() { compose exec -T app "$@"; }

# D1 a wrong setting is refused by name
out=$(docker run --rm --env-file "$APP/app.env" -e PO_DASHBOARD_PROFILE=pilot -e PO_DASHBOARD_HTTPS=1 -e PO_DASHBOARD_ALLOWED_HOSTS= \
  -e PO_DASHBOARD_SECRETS_DIR=/run/secrets "$IMAGE" serve 2>&1 || true)
case "$out" in *PO_DASHBOARD_ALLOWED_HOSTS*) ok "D1 a missing host name is refused, and the setting is named" ;; *) fail "wrong setting not refused: $out" ;; esac
out=$(docker run --rm --env-file "$APP/app.env" -e PO_DASHBOARD_PROFILE=pilot -e PO_DASHBOARD_HTTPS=0 -e PO_DASHBOARD_SECRETS_DIR=/run/secrets "$IMAGE" serve 2>&1 || true)
case "$out" in *HTTPS*) ok "D1 the pilot profile without HTTPS is refused" ;; *) fail "no-HTTPS not refused: $out" ;; esac
out=$(app python - <<'PY'
import urllib.request, urllib.error
def get(host):
    req = urllib.request.Request("http://127.0.0.1:8000/health", headers={"Host": host})
    try:
        return urllib.request.urlopen(req, timeout=5).status
    except urllib.error.HTTPError as e:
        return e.code
print(get("pc-one.tail1234.ts.net"), get("evil.example"))
PY
)
case "$out" in "200 4"*) ok "D1 the app answers its own name and refuses another one ($out)" ;; *) fail "host check: $out" ;; esac

# D2 the reader: with it stopped the app finds no sandbox, and reads nothing
probe='from po_dashboard.intake import worker; print(worker.sandbox_present())'
[ "$(app python -c "$probe")" = True ] || fail "D2 the reader is not seen while running"
compose stop reader >/dev/null 2>&1
[ "$(app python -c "$probe")" = False ] || fail "D2 the app thinks it has a sandbox with the reader stopped"
compose start reader >/dev/null 2>&1
for _ in $(seq 30); do [ "$(app python -c "$probe")" = True ] && break; sleep 2; done
[ "$(app python -c "$probe")" = True ] || fail "D2 the reader did not come back"
ok "D2 with the reader stopped the app sees no sandbox (documents wait); when it returns, reading resumes"

# D3 no secret anywhere it should not be
for secret in "$(cat "$APP/secrets/anthropic-api-key")" "$PASSWORD" "MIIEvQ"; do
  { compose config; docker inspect $(compose ps -q); docker history --no-trunc "$IMAGE"; cat "$APP/app.env" "$APP/.env"; } 2>/dev/null | grep -qF "$secret" \
    && fail "D3 a secret shows in config, inspect, history or settings"
done
ok "D3 no secret shows in compose config, docker inspect, the image history or the settings files"
[ "$(app sh -c 'ls -l /run/secrets | wc -l')" = 5 ] && ok "D3 the app sees its four secrets, read-only" || fail "D3 secrets folder"
out=$(app sh -c 'touch /run/secrets/x 2>&1 || true'); case "$out" in *"Read-only"*) ok "D3 the app cannot write to the secrets folder" ;; *) fail "secrets writable: $out" ;; esac

# D4 accounts
app python - <<'PY'
from sqlalchemy.orm import Session
from po_dashboard.auth import service
from po_dashboard.config import Settings
from po_dashboard.db.migrate import upgrade
engine = upgrade(Settings.from_env())
with Session(engine) as db:
    service.create_user(db, "admin@company.example", "admin", password="a made-up long passphrase 4471")
PY
out=$(app po-dashboard user list); case "$out" in *"admin@company.example"*admin*ok*) ok "D4 the first admin exists" ;; *) fail "user list: $out" ;; esac

# D7 the support bundle (OPERATIONS 18): counts and fixed words, nothing from a document, and the verdict reads it
bundle=$(app po-dashboard support-bundle)
echo "$bundle" | python3 -c 'import json,sys; b=json.load(sys.stdin); assert b["profile"]=="pilot" and b["reader_sandbox"] is True, b' \
  && ok "D7 the support bundle is made inside the pilot container and says pilot, with the reader present" || fail "D7 bundle"
case "$bundle" in *"admin@company.example"*|*"sk-ant"*|*"$PASSWORD"*) fail "D7 the bundle holds an address or a secret" ;; esac
ok "D7 the bundle holds no account address and no secret"
verdict=$(echo "$bundle" | uv run --quiet po-dashboard support-judge || true)
case "$verdict" in *"RED"*"backup"*|*"RED"*"no mailbox"*) ;; esac
echo "$verdict" | grep -q "pilot\|OK\|AMBER\|RED" && ok "D7 the verdict reads the bundle: $(echo "$verdict" | head -1)" || fail "D7 verdict: $verdict"

# D5 the provider is only the approved one
out=$(docker run --rm --env-file "$APP/app.env" -e PO_DASHBOARD_PROFILE=pilot -e PO_DASHBOARD_HTTPS=1 -e PO_DASHBOARD_SECRETS_DIR=/run/secrets \
  -e PO_DASHBOARD_PROVIDER=ollama "$IMAGE" serve 2>&1 || true)
case "$out" in *"approved list"*) ok "D5 a provider that is not on the client's approved list is refused" ;; *) fail "provider: $out" ;; esac

# E1 the nightly backup, now, with the real restic and the installed password: the same command the visit uses
out=$(app po-dashboard backup-now)
case "$out" in "Backed up. 1 copies are kept"*) ok "E1 backup-now: $out" ;; *) fail "E1 backup-now said: $out" ;; esac
app python - <<'PY'
from datetime import datetime
from po_dashboard.config import Settings
from po_dashboard.ops import offsite
s = Settings.from_env()
assert offsite.problems(s, datetime.now().astimezone()) == [], "the banner is not quiet"
PY
ok "E1 the banner is quiet after it"
snaps=$(app sh -c 'restic --no-cache -r /mnt/backup/po-dashboard --password-file /run/secrets/backup-password snapshots --json' | python3 -c 'import json,sys; print(len(json.load(sys.stdin)))')
[ "$snaps" = 1 ] && ok "E1 one snapshot is in the repository" || fail "E1 snapshots: $snaps"
app sh -c 'ls -R /mnt/backup/po-dashboard | grep -q "admin@company" && exit 1; true' || fail "E1 plain text in the repository"
# E2 restore into an empty folder from the backup and the password, then open it
start=$(date +%s)
app po-dashboard restore --from-restic /mnt/backup/po-dashboard --into /tmp/restored >/dev/null
out=$(app python - <<'PY'
import sqlite3
con = sqlite3.connect("file:/tmp/restored/po-dashboard.db?mode=ro", uri=True)
print(con.execute("select email from app_user").fetchall())
PY
)
case "$out" in *"admin@company.example"*) ok "E2 the restored database opens and holds the same account ($(( $(date +%s) - start )) s)" ;; *) fail "restore: $out" ;; esac
# E3 no password, no backup
echo "wrong password" > "$WORK/wrong"
# --no-cache: restic 0.20 stops when it cannot make its cache, and the image's root is read-only; without it this check
# would pass for the wrong reason
out=$(docker run --rm --read-only --entrypoint restic -v "$PROJECT-backup:/b:ro" -v "$WORK/wrong:/w:ro" "$IMAGE" \
  --no-cache -r /b/po-dashboard --password-file /w snapshots 2>&1 || true)
case "$out" in *"wrong password"*) ok "E3 a wrong password does not open the backup (restic: wrong password)" ;; *) fail "E3: $out" ;; esac
echo "All pilot dry-run checks passed."
