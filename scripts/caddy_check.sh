#!/usr/bin/env bash
# The cloud server's front door, built and attacked (TC-OPS-24, ARCHITECTURE 19.3; CI's Linux job). The image runs with
# the limits deploy/compose.production.yaml gives it, sharing the network of a container that stands where the app does.
# Only the certificate differs: a made-up authority stands in for Let's Encrypt, whose settings are checked separately.
set -euo pipefail
cd "$(dirname "$0")/.."
docker info >/dev/null 2>&1 || { echo "Start Docker first."; exit 1; }
IMAGE=po-dashboard-caddy:check NAME=po-caddy-check-$$
# the same Python image the app's Dockerfile pins
PYTHON=python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3
T=$(mktemp -d)
cleanup() { docker rm -f "$NAME" "$NAME-app" >/dev/null 2>&1 || true; rm -rf "$T"; }
trap cleanup EXIT
fail() { echo "FAIL: $1"; exit 1; }

docker build -q -t "$IMAGE" deploy/caddy >/dev/null
echo "Image size: $(docker image ls "$IMAGE" --format '{{.Size}}')"
version=$(docker run --rm --network none "$IMAGE" version)
echo "Caddy ${version%% *}"

# The settings that ship, as Caddy itself reads them.
docker run --rm --network none -e PO_DASHBOARD_PUBLIC_NAME=po.test.example "$IMAGE" \
  adapt --config /etc/caddy/Caddyfile --adapter caddyfile 2>/dev/null > "$T/config.json"
python3 - "$T/config.json" <<'PY'
import json, sys
c = json.load(open(sys.argv[1]))
assert c["admin"] == {"disabled": True, "config": {"persist": False}}, c["admin"]
(server,) = c["apps"]["http"]["servers"].values()
assert server["listen"] == [":443"] and server["protocols"] == ["h1", "h2"] and server["strict_sni_host"], server
assert "logs" not in server, "no access log"
(policy,) = c["apps"]["tls"]["automation"]["policies"]
assert policy["subjects"] == ["po.test.example"]
assert policy["issuers"] == [{"module": "acme", "challenges": {"http": {"disabled": True}}}], policy["issuers"]
print("ok: admin off, 443 only, no access log, Let's Encrypt by TLS-ALPN and no other authority")
PY
out=$(docker run --rm --network none "$IMAGE" validate --config /etc/caddy/Caddyfile --adapter caddyfile 2>&1 || true)
case "$out" in *"Valid configuration"*) fail "a missing public name was accepted" ;; *) echo "ok: with no public name it does not start" ;; esac

printf 'tls internal\n' > "$T/tls.caddy"; chmod 0755 "$T"; chmod 0644 "$T/tls.caddy"
# The stand-in's container owns the network, with the port rule cloud-init.yaml sets on the server.
docker run -d --name "$NAME-app" --sysctl net.ipv4.ip_unprivileged_port_start=443 \
  -v "$PWD/scripts/caddy_client_checks.py:/checks.py:ro" "$PYTHON" sleep 600 >/dev/null
docker run -d --name "$NAME" --network "container:$NAME-app" --user 10002:10002 --read-only --tmpfs /tmp \
  --cap-drop ALL --security-opt no-new-privileges:true --memory 512m --pids-limit 256 \
  --tmpfs /data:uid=10002,gid=10002,mode=0700 -v "$T/tls.caddy:/etc/caddy/tls.caddy:ro" \
  -e PO_DASHBOARD_PUBLIC_NAME=po.test.example "$IMAGE" >/dev/null
docker exec "$NAME-app" python /checks.py app-down || { docker logs "$NAME" 2>&1 | tail -20; fail "a check failed"; }
docker exec "$NAME-app" python /checks.py behaviour || { docker logs "$NAME" 2>&1 | tail -20; fail "a check failed"; }

logs=$(docker logs "$NAME" 2>&1)
case "$logs" in *'"status":502'*) ;; *) fail "the 502 was not logged, so the next check would prove nothing" ;; esac
case "$logs" in *MUST-NOT-BE-LOGGED*|*STATE-TOO*) fail "a callback's code, state or cookie is in the log" ;; esac
echo "ok: the error is logged without the callback's code, state or cookie"
[ "$(docker inspect -f '{{.State.Running}} {{.RestartCount}}' "$NAME")" = "true 0" ] || fail "Caddy stopped"
# Without the port rule an ordinary user cannot open 443: the line in cloud-init.yaml is what lets it.
out=$(docker run --rm --sysctl net.ipv4.ip_unprivileged_port_start=1024 --user 10002:10002 --cap-drop ALL \
  --security-opt no-new-privileges:true --tmpfs /tmp --tmpfs /data:uid=10002,gid=10002,mode=0700 \
  -e PO_DASHBOARD_PUBLIC_NAME=po.test.example -v "$T/tls.caddy:/etc/caddy/tls.caddy:ro" "$IMAGE" 2>&1 || true)
case "$out" in *"permission denied"*) echo "ok: without the server's port rule it cannot open 443" ;; *) fail "443 opened without the port rule" ;; esac
echo "All front door checks passed."
