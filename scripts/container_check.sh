#!/usr/bin/env bash
# Builds the app image and checks its fences (GL-4, ARCHITECTURE 18.1; TC-OPS-13). Needs a running Docker. Uses throwaway
# settings and an empty secrets folder: no real document, key or data is involved. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."
docker info >/dev/null 2>&1 || { echo "Start Docker first."; exit 1; }
NAME=pod-check IMAGE=po-dashboard:check
SECRETS=$(mktemp -d)
cleanup() { docker rm -f "$NAME" >/dev/null 2>&1 || true; docker volume rm "$NAME-data" >/dev/null 2>&1 || true; rm -rf "$SECRETS"; }
trap cleanup EXIT
fail() { echo "FAIL: $1"; exit 1; }

docker build -q -t "$IMAGE" . >/dev/null
echo "Image size: $(docker image ls "$IMAGE" --format '{{.Size}}')"

docker run -d --name "$NAME" --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true \
  -v "$NAME-data:/data" -v "$SECRETS:/run/secrets:ro" \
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
echo "All container checks passed."
