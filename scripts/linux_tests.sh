#!/usr/bin/env bash
# The whole test suite on Linux, against the reader container (GL-4, ARCHITECTURE 18.2, 18.9; TC-OPS-16). Builds the
# image and its test stage, starts the reader exactly as deploy/compose.yaml does, and runs pytest in the test image as
# the app user with the app pointed at the reader's socket: every document the tests read, hostile ones included, goes
# through the container's fence. The Mac-only tests (Keychain, sandbox-exec) skip themselves. With arguments, runs only
# those tests (`scripts/linux_tests.sh tests/test_hostile.py`). Needs a running Docker. Synthetic bytes only.
# Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."
docker info >/dev/null 2>&1 || { echo "Start Docker first."; exit 1; }
READER=pod-linux-reader SOCKET=pod-linux-socket
cleanup() { docker rm -f "$READER" >/dev/null 2>&1 || true; docker volume rm "$SOCKET" >/dev/null 2>&1 || true; }
trap cleanup EXIT
fail() { echo "FAIL: $1"; exit 1; }

docker build -q -t po-dashboard:check . >/dev/null
docker build -q --target test -t po-dashboard:test . >/dev/null

docker run -d --name "$READER" --no-healthcheck --init --user 0:10001 --network none --ipc none --read-only --cap-drop ALL \
  --cap-add SETUID --cap-add SETGID --security-opt no-new-privileges:true --memory 2g --pids-limit 64 \
  -v "$SOCKET:/run/reader" po-dashboard:check reader >/dev/null
for _ in $(seq 20); do docker logs "$READER" 2>&1 | grep -q "reader: ready" && break; sleep 1; done
logs=$(docker logs "$READER" 2>&1)
case "$logs" in *"reader: ready"*) echo "ok: the reader passed its self-check and serves" ;; *) fail "the reader did not start: $logs" ;; esac

docker run --rm --tmpfs /tmp:rw,exec --tmpfs /home/app:uid=10001,gid=10001 -e HOME=/home/app \
  -v "$SOCKET:/run/reader" -e PO_DASHBOARD_READER_SOCKET=/run/reader/reader.sock \
  po-dashboard:test -q -p no:cacheprovider -p no:warnings "$@" \
  || fail "a test failed on Linux against the reader container"
leftover=$(docker exec "$READER" sh -c 'for p in /proc/[0-9]*; do [ "$(stat -c %u "$p")" = 10003 ] && echo "$p"; done; true')
[ -z "$leftover" ] || fail "a reading process or its child is left in the reader: $leftover"
echo "ok: nothing of any reading is left in the reader"
echo "All Linux tests passed."
