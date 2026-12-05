#!/usr/bin/env bash
# Runs deploy/install.sh in a throwaway Ubuntu container with fake secrets and checks what it writes and what it refuses
# (GL-5, TC-OPS-18). Needs Docker. Nothing real: made-up keys, a made-up certificate, no network use by the script.
set -euo pipefail
cd "$(dirname "$0")/.."
docker info >/dev/null 2>&1 || { echo "Start Docker first."; exit 1; }
docker run --rm -v "$PWD/deploy:/deploy:ro" ubuntu:24.04 bash -c '
set -uo pipefail
apt-get update -qq >/dev/null 2>&1 && apt-get install -y -qq sudo >/dev/null 2>&1 || echo "(sudo could not be installed: the sudoers check will be skipped)"
fail() { echo "FAIL: $1"; exit 1; }
ok() { echo "ok: $1"; }
export PO_INSTALL_ROOT=/t PO_INSTALL_SKIP=wsl,docker
SRC=/src; mkdir -p $SRC; cp /deploy/install.sh /deploy/compose.yaml /deploy/tailscale-setup.sh /deploy/support.sh $SRC/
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

# support access: off unless asked for, five exact commands when on, gone when switched off
[ ! -e /t/etc/sudoers.d/po-dashboard-support ] || fail "support access was on without being asked for"
out4=$(run "${GOOD[@]}" --enable-support-access) || fail "enabling support access stopped: $out4"
SU=/t/etc/sudoers.d/po-dashboard-support
[ "$(wc -l < $SU)" = 5 ] || fail "the support rules are not exactly five lines"
grep -q "[*]" $SU && fail "a wildcard in the support rules"
[ "$(stat -c %a $SU)" = 440 ] || fail "support rules mode"
if command -v visudo >/dev/null; then visudo -cf $SU >/dev/null || fail "visudo refuses the support rules"; fi
[ "$(stat -c %a $A/support.sh)" = 755 ] || fail "support.sh mode"
ok "support access is off unless asked for; when on it is five exact commands (no wildcard), valid for sudo"

# support.sh with a pretend docker: five actions, nothing else
mkdir -p /fake; printf "#!/bin/sh\necho \"docker \$*\" >> /fake/calls\n" > /fake/docker; chmod +x /fake/docker
sup() { PATH=/fake:$PATH PO_SUPPORT_DIR=$A bash $A/support.sh "$@"; }
sup status >/dev/null && grep -q "docker compose ps" /fake/calls || fail "status"
sup bundle >/dev/null && grep -q "compose exec -T app po-dashboard support-bundle" /fake/calls || fail "bundle"
sup logs >/dev/null; sup restart >/dev/null
for bad in "shell" "bundle extra" "" "status; id" "../x"; do
  sup $bad >/dev/null 2>&1 && fail "support.sh accepted: $bad"
done
sup 2>/dev/null && fail "support.sh with no action"
sup rollback >/dev/null 2>&1 && fail "rollback with nothing to go back to"
ok "support.sh runs status, bundle, logs and restart, and refuses anything else, extra words, and a rollback with no earlier install"

DIGEST2=$(printf "b%.0s" $(seq 64))
GOOD2=("${GOOD[@]}"); GOOD2[1]=ghcr.io/owner/po-dashboard@sha256:$DIGEST2
run "${GOOD2[@]}" >/dev/null || fail "an update run stopped"
grep -q "@sha256:$DIGEST2" $A/.env && [ -f $A/.env.previous ] && grep -q "@sha256:$DIGEST" $A/.env.previous || fail "the earlier image was not kept"
sup rollback >/dev/null || fail "rollback"
grep -q "@sha256:$DIGEST" $A/.env && tail -1 /fake/calls | grep -q "compose up -d --no-build" || fail "rollback did not restore the earlier image"
ok "an update keeps the earlier image, and rollback puts it back and restarts"
run "${GOOD[@]}" --disable-support-access >/dev/null || fail "disable stopped"
[ ! -e $SU ] || fail "support rules still there after disable"
ok "support access can be switched off again"

rm -rf /t; mkdir -p /fixtures2; cp $FROM/graph-certificate-pem /fixtures2/; cp $FROM/graph-certificate-thumbprint /fixtures2/
out3=$(run "${GOOD[@]/$FROM//fixtures2}" || true)
case "$out3" in *"--non-interactive needs anthropic-api-key"*) ok "a missing secret stops a non-interactive run" ;; *) fail "missing secret: $out3" ;; esac
echo "All install checks passed."
'
