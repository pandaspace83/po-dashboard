#!/usr/bin/env bash
# The cloud server's fence around Azure's metadata service (TC-OPS-26, DEF-064, DEC-111, ARCHITECTURE 19.4; CI's Linux job): the
# rules are taken out of deploy/azure/cloud-init.yaml and loaded into a real kernel, on the server's own Ubuntu, with a
# stand-in answering at Azure's two addresses. Needs Docker. Nothing outside the one throwaway container is changed.
set -euo pipefail
cd "$(dirname "$0")/.."
docker info >/dev/null 2>&1 || { echo "Start Docker first."; exit 1; }
UBUNTU=ubuntu:24.04@sha256:b70dd3c4c01054b2d52f59986b17a9b070612a0a8eee1bc8a8dde885bd120e18
NAME=po-fence-check-$$
T=$(mktemp -d)
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true; rm -rf "$T"' EXIT
uv run python - "$T/po-fence.nft" <<'PY'
import sys, yaml
from pathlib import Path
files = yaml.safe_load(Path("deploy/azure/cloud-init.yaml").read_text())["write_files"]
(rules,) = [f["content"] for f in files if f["path"] == "/etc/po-fence.nft"]
Path(sys.argv[1]).write_text(rules)
PY
chmod 0755 "$T"; chmod 0644 "$T/po-fence.nft"
docker run -d --name "$NAME" --cap-add NET_ADMIN -v "$T/po-fence.nft:/etc/po-fence.nft:ro" "$UBUNTU" sleep 600 >/dev/null
docker exec -i "$NAME" bash -s <<'IN'
set -euo pipefail
fail() { echo "FAIL: $1"; exit 1; }
export DEBIAN_FRONTEND=noninteractive
{ apt-get update && apt-get install -y --no-install-recommends nftables curl python3-minimal iproute2 util-linux; } >/dev/null 2>&1 || fail "the tools could not be installed"
ip addr add 169.254.169.254/32 dev lo; ip addr add 168.63.129.16/32 dev lo
cat > /standin.py <<'PY'
import socket, threading
def serve(address, port):
    s = socket.create_server((address, port))
    while True:
        c, _ = s.accept(); c.recv(4096); c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok"); c.close()
for where in (("169.254.169.254", 80), ("168.63.129.16", 80), ("168.63.129.16", 53), ("127.0.0.1", 8000)):
    threading.Thread(target=serve, args=where).start()
PY
python3 /standin.py & 
for _ in $(seq 100); do curl -fsS -m 1 http://127.0.0.1:8000/ >/dev/null 2>&1 && break; sleep 0.1; done
# asks as a user, with no capability and no way to gain one, as the containers run
ask() { [ "$(setpriv --reuid "$1" --regid "$1" --clear-groups --bounding-set=-all --no-new-privs curl -sS -m 3 "http://$2/" 2>/dev/null)" = ok ]; }
CADDY=10002 APP=10001
for who in "$CADDY" "$APP"; do ask "$who" 169.254.169.254 || fail "the stand-in does not answer user $who, so this would prove nothing"; done
nft -f /etc/po-fence.nft; nft -f /etc/po-fence.nft   # twice: loading it again must not double or refuse
[ "$(nft list table inet po_fence | grep -c 'reject')" = 4 ] || fail "loading the rules twice doubled them"
echo "ok: the server's rules load, twice"
for who in "$CADDY" 65534; do
  ! ask "$who" 169.254.169.254 || fail "user $who reached the metadata service"
  ! ask "$who" 168.63.129.16 || fail "user $who reached Azure's agent address"
done
echo "ok: Caddy's user and nobody are refused at both of Azure's addresses"
ask "$APP" 169.254.169.254 || fail "the app's user cannot reach the metadata service, so restic cannot sign in to the backups"
! ask "$APP" 168.63.129.16 || fail "the app's user reached Azure's agent address"
echo "ok: the app's user reaches the metadata service (restic's sign-in, DEC-111) and not the agent address"
curl -fsS -m 3 http://169.254.169.254/ >/dev/null || fail "root cannot reach the metadata service, so no secret would be fetched"
curl -fsS -m 3 http://168.63.129.16/ >/dev/null || fail "root cannot reach Azure's agent address"
echo "ok: root, which fetches the secrets, still reaches them"
ask "$CADDY" 168.63.129.16:53 || fail "Azure's name service is refused"
ask "$CADDY" 127.0.0.1:8000 || fail "Caddy cannot reach the app"
echo "ok: names and the app itself are still reached"
IN
echo "All fence checks passed."
