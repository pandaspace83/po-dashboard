#!/usr/bin/env bash
# Builds the image and checks the fences of the app container (TC-OPS-13), the reader container (TC-OPS-14) and the
# nightly backups with the real restic (TC-OPS-15)
# (GL-4, ARCHITECTURE 18.1, 18.2). Needs a running Docker. Throwaway settings, an empty secrets folder and synthetic
# bytes: no real document, key or data is involved. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."
docker info >/dev/null 2>&1 || { echo "Start Docker first."; exit 1; }
NAME=pod-check READER=pod-check-reader IMAGE=po-dashboard:check
SECRETS=$(mktemp -d)
cleanup() {
  docker rm -f "$NAME" "$READER" "$READER-bad" >/dev/null 2>&1 || true
  docker volume rm "$NAME-data" "$NAME-socket" "$NAME-other" >/dev/null 2>&1 || true
  rm -rf "$SECRETS"
}
trap cleanup EXIT
fail() { echo "FAIL: $1"; exit 1; }

docker build -q -t "$IMAGE" . >/dev/null
echo "Image size: $(docker image ls "$IMAGE" --format '{{.Size}}')"
# restic is the one built from source with the Dockerfile's Go, and cannot replace itself (TC-SEC-08, DEC-111)
go=$(sed -n 's/^FROM golang:\([0-9.]*\)-alpine@.* AS restic$/\1/p' Dockerfile)
version=$(docker run --rm --entrypoint restic "$IMAGE" version)
case "$version" in "restic 0.20.0 compiled with go$go on linux/"*) echo "ok: $version" ;; *) fail "restic is not the one built here: $version" ;; esac
docker run --rm --entrypoint restic "$IMAGE" self-update >/dev/null 2>&1 && fail "restic can replace itself"
echo "ok: restic has no self-update"

# the reader container, as deploy/compose.yaml runs it
READER_FLAGS=(--no-healthcheck --init --user 0:10001 --network none --ipc none --read-only --cap-drop ALL --cap-add SETUID
  --cap-add SETGID --security-opt no-new-privileges:true --memory 2g --pids-limit 64)
docker run -d --name "$READER" "${READER_FLAGS[@]}" -v "$NAME-socket:/run/reader" "$IMAGE" reader >/dev/null
for _ in $(seq 20); do docker logs "$READER" 2>&1 | grep -q "reader: ready" && break; sleep 1; done
logs=$(docker logs "$READER" 2>&1)
case "$logs" in *"reader: ready"*) echo "ok: the reader passed its own self-check and serves" ;; *) fail "the reader did not start: $logs" ;; esac

docker run -d --name "$NAME" --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true \
  -v "$NAME-data:/data" -v "$SECRETS:/run/secrets:ro" -v "$NAME-socket:/run/reader" \
  -v "$PWD/scripts/container_reader_checks.py:/checks/reader.py:ro" \
  -v "$PWD/scripts/container_backup_checks.py:/checks/backup.py:ro" \
  --tmpfs /mnt/backup:rw,uid=10001,gid=10001,mode=0700 \
  -e PO_DASHBOARD_READER_SOCKET=/run/reader/reader.sock \
  -e PO_DASHBOARD_PROFILE=pilot -e PO_DASHBOARD_HTTPS=1 -e PO_DASHBOARD_SECRETS_DIR=/run/secrets \
  -e PO_DASHBOARD_ALLOWED_HOSTS=po.test.example -e PO_DASHBOARD_PROVIDER=ollama \
  -e PO_DASHBOARD_APPROVED_PROVIDERS=ollama "$IMAGE" >/dev/null
for _ in $(seq 30); do
  [ "$(docker inspect -f '{{.State.Health.Status}}' "$NAME")" = healthy ] && break
  sleep 3
done
[ "$(docker inspect -f '{{.State.Health.Status}}' "$NAME")" = healthy ] || fail "the app did not become healthy"
echo "ok: healthy"

[ "$(docker exec "$NAME" id -u)" = 10001 ] || fail "not running as the app user"; echo "ok: runs as a non-root user"
docker exec "$NAME" sh -c 'touch /app/x' 2>/dev/null && fail "the app folder is writable"; echo "ok: root is read-only"
docker exec "$NAME" sh -c 'touch /data/ok' || fail "/data is not writable"; echo "ok: /data is writable"
docker exec "$NAME" which tesseract >/dev/null || fail "Tesseract is missing"; echo "ok: Tesseract is present"
[ "$(docker exec "$NAME" sh -c 'for p in /proc/[0-9]*; do tr "\0" " " < $p/cmdline; echo; done' | grep -c 'po-dashboard [s]erve')" = 1 ] \
  || fail "the app is not exactly one process"; echo "ok: exactly one app process"
docker exec "$NAME" sh -c 'test ! -e /app/real-docs && test ! -e /app/tests && test ! -e /app/docs' \
  || fail "real-docs, tests or docs are in the image"; echo "ok: no real-docs, tests or docs in the image"

# the output is read first, then searched: `grep -q` on a pipe can fail under pipefail
out=$(docker run --rm -e PO_DASHBOARD_PROFILE=pilot "$IMAGE" serve 2>&1 || true)
case "$out" in *"must be set explicitly"*) echo "ok: a pilot with no provider settings is refused" ;; *) fail "a pilot with no provider settings was not refused" ;; esac
out=$(docker run --rm -e PO_DASHBOARD_PROFILE=pilot -e PO_DASHBOARD_HTTPS=1 -e PO_DASHBOARD_SECRETS_DIR=/run/secrets \
  -e PO_DASHBOARD_ALLOWED_HOSTS=po.test.example -e PO_DASHBOARD_PROVIDER=anthropic \
  -e PO_DASHBOARD_APPROVED_PROVIDERS=ollama "$IMAGE" serve 2>&1 || true)
case "$out" in *"approved list"*) echo "ok: an unapproved provider is refused" ;; *) fail "an unapproved provider was not refused" ;; esac
# the reader, used by the app (TC-OPS-14)
docker exec "$NAME" python /checks/reader.py || fail "a reader check from the app failed"
leftover=$(docker exec "$READER" sh -c 'for p in /proc/[0-9]*; do [ "$(stat -c %u "$p")" = 10003 ] && echo "$p"; done; true')
[ -z "$leftover" ] || fail "a reading process or its child is left in the reader: $leftover"
echo "ok: nothing of a stopped reading is left behind, not even a zombie"
for who in 10003 0; do
  out=$(docker exec -u "$who" "$NAME" python -c 'from po_dashboard.intake import worker; print(worker.sandbox_present())' 2>/dev/null)
  [ "$out" = False ] || fail "user $who in the app container could use the reader"
done
echo "ok: no user in the app container but the app can use the reader"

# nightly encrypted backups with the real restic (TC-OPS-15)
docker exec -e PO_DASHBOARD_SECRETS_DIR=/tmp/s -e PO_DASHBOARD_BACKUP_REPO=/mnt/backup/po "$NAME" python /checks/backup.py \
  || fail "a backup check failed"

# a reader set up wrongly serves nothing (fail closed, DEC-101 (1))
bad() {  # $1: words; the rest: changed docker run flags
  local words=$1; shift
  docker rm -f "$READER-bad" >/dev/null 2>&1 || true
  out=$(docker run --name "$READER-bad" "$@" -v "$NAME-other:/run/reader" "$IMAGE" reader 2>&1 || true)
  case "$out" in *"serving nothing"*) echo "ok: a reader $words serves nothing" ;; *) fail "a reader $words still served" ;; esac
}
bad "with no init" --user 0:10001 --network none --read-only --cap-drop ALL --cap-add SETUID --cap-add SETGID
bad "with a network" --init --user 0:10001 --read-only --cap-drop ALL --cap-add SETUID --cap-add SETGID
bad "that can see the data" --init --user 0:10001 --network none --read-only --cap-drop ALL --cap-add SETUID \
  --cap-add SETGID -v "$NAME-data:/data"
bad "with a writable root" --init --user 0:10001 --network none --cap-drop ALL --cap-add SETUID --cap-add SETGID
echo "All container checks passed."
