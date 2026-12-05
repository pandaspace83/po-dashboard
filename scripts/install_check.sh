#!/usr/bin/env bash
# Runs deploy/install.sh in a throwaway Ubuntu container with fake secrets and checks what it writes and what it refuses
# (GL-5, TC-OPS-18). Needs Docker. Nothing real: made-up keys, a made-up certificate, no network use by the script.
set -euo pipefail
cd "$(dirname "$0")/.."
docker info >/dev/null 2>&1 || { echo "Start Docker first."; exit 1; }
docker run --rm -v "$PWD/deploy:/deploy:ro" ubuntu:24.04 bash -c '
set -uo pipefail
fail() { echo "FAIL: $1"; exit 1; }
ok() { echo "ok: $1"; }
export PO_INSTALL_ROOT=/t PO_INSTALL_SKIP=wsl,docker
SRC=/src; mkdir -p $SRC; cp /deploy/install.sh /deploy/compose.yaml /deploy/tailscale-setup.sh $SRC/
FROM=/fixtures; mkdir -p $FROM
echo "sk-ant-api03-$(printf "x%.0s" $(seq 40))" > $FROM/anthropic-api-key
printf -- "-----BEGIN PRIVATE KEY-----\nMIIEvQ\n-----END PRIVATE KEY-----\n" > $FROM/graph-certificate-pem
echo "ab:cd:ef:01:23:45:67:89:ab:cd:ef:01:23:45:67:89:ab:cd:ef:01" > $FROM/graph-certificate-thumbprint
DIGEST=$(printf "a%.0s" $(seq 64))
GOOD=(--image ghcr.io/owner/po-dashboard@sha256:$DIGEST --tenant-id 11111111-2222-3333-4444-555555555555
  --client-id 66666666-7777-8888-9999-000000000000 --mailbox purchasing@company.example
  --other-mailbox someone.else@company.example --host pc-one.tail1234.ts.net --model claude-sonnet-5-5 --effort high
  --daily-token-limit 2000000 --backup-windows-path "C:\Users\Sam Client\OneDrive\po backups" --secrets-from $FROM --non-interactive)
run() { bash $SRC/install.sh "$@" 2>&1; }

# refusals, each before anything is written
for bad in "--image po-dashboard:latest" "--tenant-id bad/id" "--mailbox nobody" "--other-mailbox purchasing@company.example" \
           "--host localhost" "--model gpt-4" "--effort turbo" "--daily-token-limit 0" "--days 999" "--backup-windows-path /mnt/c/x"; do
  out=$(run "${GOOD[@]}" $bad || true)
  case "$out" in *"STOP:"*) ;; *) fail "not refused: $bad: $out" ;; esac
done
[ ! -e /t/opt/po-dashboard/app.env ] || fail "a refused run still wrote settings"
ok "ten wrong settings are each refused before anything is written"

out=$(run "${GOOD[@]}") || fail "the good run stopped: $out"
A=/t/opt/po-dashboard
[ "$(stat -c %a $A/secrets/anthropic-api-key)" = 400 ] || fail "secret mode"
[ "$(stat -c %u $A/secrets/anthropic-api-key)" = 10001 ] || { [ "$(id -u)" = 0 ] && fail "secret owner"; }
[ "$(stat -c %a $A/secrets)" = 500 ] || fail "secrets folder mode"
for n in anthropic-api-key graph-certificate-pem graph-certificate-thumbprint backup-password; do [ -s $A/secrets/$n ] || fail "missing secret $n"; done
[ "$(cat $A/secrets/graph-certificate-thumbprint)" = ABCDEF0123456789ABCDEF0123456789ABCDEF01 ] || fail "thumbprint not cleaned"
[ "$(wc -c < $A/secrets/backup-password)" = 29 ] || fail "backup password length"
ok "four secrets saved read-only (0400), folder 0500, owner 10001, thumbprint cleaned"

if grep -rqE "sk-ant|PRIVATE KEY|$(cat $A/secrets/backup-password)" $A/app.env $A/.env $A/compose.yaml; then fail "a secret is in a settings file"; fi
case "$out" in *"sk-ant"*|*"PRIVATE KEY"*) fail "a secret was printed" ;; esac
ok "no secret in app.env, .env or compose.yaml, and the key and certificate were never printed"

[ -x $A/tailscale-setup.sh ] || fail "the Tailscale script is not installed beside the settings"
grep -qx "PO_DASHBOARD_ALLOWED_HOSTS=pc-one.tail1234.ts.net" $A/app.env || fail "host"
grep -qx "PO_DASHBOARD_APPROVED_PROVIDERS=anthropic" $A/app.env || fail "approved list"
grep -q "@sha256:$DIGEST" $A/.env || fail "image digest"
ok "settings carry the host, the one approved provider and the image pinned by digest"

grep -qx "enabled=false" /t/etc/wsl.conf && grep -q "systemd=true" /t/etc/wsl.conf && grep -q "mountFsTab=true" /t/etc/wsl.conf || fail "wsl.conf"
grep -q "C:\\\\Users\\\\Sam\\\\040Client\\\\OneDrive\\\\po\\\\040backups /mnt/backup drvfs" /t/etc/fstab || fail "fstab line: $(cat /t/etc/fstab)"
ok "wsl.conf turns off the C: drive and Windows programs; the one backup folder is in fstab with its spaces escaped"

before=$(cat $A/secrets/backup-password)
out2=$(run "${GOOD[@]}") || fail "the second run stopped: $out2"
[ "$(cat $A/secrets/backup-password)" = "$before" ] || fail "the backup password was replaced"
[ "$(grep -c "po-dashboard backup folder" /t/etc/fstab)" = 1 ] || fail "fstab line repeated"
case "$out2" in *"kept: secret backup-password"*) ;; *) fail "second run did not keep the password" ;; esac
ok "a second run keeps every secret (the backup password is not replaced) and does not repeat the fstab line"

rm -rf /t; mkdir -p /fixtures2; cp $FROM/graph-certificate-pem /fixtures2/; cp $FROM/graph-certificate-thumbprint /fixtures2/
out3=$(run "${GOOD[@]/$FROM//fixtures2}" || true)
case "$out3" in *"--non-interactive needs anthropic-api-key"*) ok "a missing secret stops a non-interactive run" ;; *) fail "missing secret: $out3" ;; esac
echo "All install checks passed."
'
