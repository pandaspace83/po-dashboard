#!/usr/bin/env bash
# A night's backup from the cloud server to Azure as the server's own identity, past the fence, and a restore from it
# (TC-OPS-27, PT-B.3.2, DEC-111, ARCHITECTURE 19.5; CI's Linux job). The real image and restic, run as the app runs,
# with the cloud server's settings. Around it, on a test network with no way out: a stand-in for Azure's metadata
# service at its own address, Microsoft's storage emulator (Azurite) answering HTTPS as the storage account and taking
# only a token, and the fence from deploy/azure/cloud-init.yaml in the app container's network. A throwaway certificate
# authority, account and password; synthetic bytes. Nothing reaches Azure. Needs Docker. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."
docker info >/dev/null 2>&1 || { echo "Start Docker first."; exit 1; }
IMAGE=po-dashboard:check
# Azurite 3.38.0, Microsoft's storage emulator, pinned by digest (504 MB). Dependabot does not read this file: look for
# a newer one when the restic or Azure SDK in the image changes. Azurite sends telemetry unless told not to: never here.
AZURITE=mcr.microsoft.com/azure-storage/azurite:3.38.0@sha256:c26024d62bf4a5b88a40968afd217234c00e1fc9a4790dc6105d1ca7979f6eec
UBUNTU=ubuntu:24.04@sha256:b70dd3c4c01054b2d52f59986b17a9b070612a0a8eee1bc8a8dde885bd120e18 # as fence_check.sh
ACCOUNT=pobackups01 # made up; Azure's own form, as PO_DASHBOARD_BACKUP_ACCOUNT takes it
N=po-azure-check-$$
T=$(mktemp -d)
cleanup() {
  docker rm -f "$N-app" "$N-azurite" "$N-metadata" >/dev/null 2>&1 || true
  docker network rm "$N" >/dev/null 2>&1 || true
  rm -rf "$T"
}
trap cleanup EXIT
fail() { echo "FAIL: $1"; exit 1; }

docker build -q -t "$IMAGE" . >/dev/null
# nft, to load the server's fence into the app container's network; built here because that network has no way out
docker build -q -t po-fence-tools:check - >/dev/null <<EOF
FROM $UBUNTU
RUN apt-get update && apt-get install -y --no-install-recommends nftables && rm -rf /var/lib/apt/lists/*
EOF

# a throwaway certificate authority and the storage account's certificate; the image's own list of authorities plus
# this one is laid over the app container's list, the only change to the app container for the check
uv run python - "$T" "$ACCOUNT" <<'PY'
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

out, account = Path(sys.argv[1]), sys.argv[2]
now = datetime.now(UTC)
def name(words): return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, words)])
def usage(**on):
    flags = dict.fromkeys(("digital_signature", "content_commitment", "key_encipherment", "data_encipherment",
        "key_agreement", "key_cert_sign", "crl_sign", "encipher_only", "decipher_only"), False)
    return x509.KeyUsage(**(flags | on))
ca_key, key = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())
ca = (x509.CertificateBuilder().subject_name(name("TC-OPS-27 throwaway CA")).issuer_name(name("TC-OPS-27 throwaway CA"))
      .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
      .not_valid_before(now - timedelta(minutes=5)).not_valid_after(now + timedelta(hours=2))
      .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
      .add_extension(usage(key_cert_sign=True, crl_sign=True), critical=True)
      .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
      .sign(ca_key, hashes.SHA256()))
host = f"{account}.blob.core.windows.net"
leaf = (x509.CertificateBuilder().subject_name(name(host)).issuer_name(ca.subject).public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5)).not_valid_after(now + timedelta(hours=2))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(host)]), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(usage(digital_signature=True), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256()))
pem = serialization.Encoding.PEM
(out / "ca.pem").write_bytes(ca.public_bytes(pem))
(out / "cert.pem").write_bytes(leaf.public_bytes(pem))
(out / "key.pem").write_bytes(key.private_bytes(pem, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
PY
docker run --rm --entrypoint cat "$IMAGE" /etc/ssl/certs/ca-certificates.crt >"$T/bundle.pem"
cat "$T/ca.pem" >>"$T/bundle.pem"
# the fence, as the server loads it at boot
uv run python - "$T/po-fence.nft" <<'PY'
import sys, yaml
from pathlib import Path
files = yaml.safe_load(Path("deploy/azure/cloud-init.yaml").read_text())["write_files"]
(rules,) = [f["content"] for f in files if f["path"] == "/etc/po-fence.nft"]
Path(sys.argv[1]).write_text(rules)
PY
chmod 0755 "$T"; chmod 0644 "$T/bundle.pem" "$T/po-fence.nft"

# the test network: Azure's link-local range, so the stand-in sits at the metadata service's own address; --internal,
# so nothing on it can reach the internet, Azure included
docker network create --internal --subnet 169.254.169.0/24 "$N" >/dev/null
key=$(head -c 32 /dev/urandom | base64)
docker run -d --name "$N-azurite" --network "$N" --ip 169.254.169.10 --network-alias "$ACCOUNT.blob.core.windows.net" \
  -e AZURITE_ACCOUNTS="$ACCOUNT:$key" -v "$T:/tls:ro" "$AZURITE" azurite-blob --blobHost 0.0.0.0 --blobPort 443 \
  --cert /tls/cert.pem --key /tls/key.pem --oauth basic --disableTelemetry --location /tmp/az --skipApiVersionCheck \
  >/dev/null # --skipApiVersionCheck: restic's Azure library asks for a newer service version than Azurite knows
docker run -d --name "$N-metadata" --network "$N" --ip 169.254.169.254 --read-only --cap-drop ALL \
  --security-opt no-new-privileges:true -v "$PWD/scripts/azure_standin.py:/standin.py:ro" \
  -v "$T/bundle.pem:/bundle.pem:ro" --entrypoint python "$IMAGE" -u /standin.py serve >/dev/null
for _ in $(seq 60); do docker logs "$N-azurite" 2>&1 | grep -q "successfully listening" && break; sleep 1; done
admin() { docker exec "$N-metadata" python /standin.py storage "$1" "$2" "$ACCOUNT" /bundle.pem; }
[ "$(admin PUT '/restic?restype=container')" = 201 ] || fail "the container could not be made"
echo "ok: the storage emulator answers HTTPS as the account, and the container is made as backup.bicep makes it"

# the app container, as compose runs it, with the cloud server's settings
docker run -d --name "$N-app" --network "$N" --user 10001:10001 --read-only --tmpfs /tmp \
  --tmpfs /data:rw,uid=10001,gid=10001,mode=0700 --cap-drop ALL --security-opt no-new-privileges:true \
  -v "$T/bundle.pem:/etc/ssl/certs/ca-certificates.crt:ro" \
  -v "$PWD/scripts/container_azure_checks.py:/checks/azure.py:ro" \
  -e PO_DASHBOARD_PROFILE=production -e PO_DASHBOARD_HTTPS=1 -e PO_DASHBOARD_SECRETS_DIR=/tmp/s \
  -e PO_DASHBOARD_ALLOWED_HOSTS=po.test.example -e PO_DASHBOARD_PROVIDER=ollama -e PO_DASHBOARD_APPROVED_PROVIDERS=ollama \
  -e PO_DASHBOARD_ENTRA_TENANT_ID=00000000-0000-4000-8000-000000000001 \
  -e PO_DASHBOARD_ENTRA_CLIENT_ID=00000000-0000-4000-8000-000000000002 -e PO_DASHBOARD_DATA=/data \
  -e PO_DASHBOARD_BACKUP_REPO=azure:restic:/ -e PO_DASHBOARD_BACKUP_ACCOUNT="$ACCOUNT" \
  --entrypoint sleep "$IMAGE" 1800 >/dev/null
reach() {  # $1: user, $2: address, $3: port; succeeds when that user can open a connection there
  docker exec -u "$1" "$N-app" python -c "import socket, sys; socket.create_connection((sys.argv[1], int(sys.argv[2])), 3)" \
    "$2" "$3" >/dev/null 2>&1
}
reach 10002 169.254.169.254 80 || fail "Caddy's user cannot reach the stand-in before the fence, so this would prove nothing"
! reach 10001 1.1.1.1 443 || fail "the test network has a way out"
docker run --rm --network "container:$N-app" --cap-add NET_ADMIN -v "$T/po-fence.nft:/etc/po-fence.nft:ro" \
  po-fence-tools:check nft -f /etc/po-fence.nft
! reach 10002 169.254.169.254 80 || fail "Caddy's user reached the metadata service through the fence"
reach 10001 169.254.169.254 80 || fail "the fence refuses the app's user, so restic could not sign in"
echo "ok: the server's fence is up in the app's network: Caddy's user is refused, the app's user gets through"

docker exec "$N-app" python /checks/azure.py nights || fail "a nightly check failed"
out=$(docker exec "$N-app" po-dashboard backup-now 2>&1) || fail "backup-now did not work: $out"
case "$out" in "Backed up. 3 copies are kept"*) echo "ok: po-dashboard backup-now backs up to Azure" ;; *) fail "backup-now said: $out" ;; esac
out=$(docker exec "$N-app" po-dashboard restore --from-restic azure:restic:/ --into /tmp/rebuilt 2>&1) || fail "the restore command failed: $out"
case "$out" in "Restored 1 stored originals"*) echo "ok: po-dashboard restore --from-restic azure:restic:/ restores" ;; *) fail "restore said: $out" ;; esac

asked=$(docker logs "$N-metadata" 2>&1 | grep -c "answered 200 to $(docker inspect -f "{{(index .NetworkSettings.Networks \"$N\").IPAddress}}" "$N-app") for https://storage.azure.com" || true)
[ "$asked" -ge 1 ] || fail "restic never asked the metadata service for a storage token"
echo "ok: restic signed in as the server's identity, through the metadata service ($asked token(s))"
stored=$(docker exec "$N-azurite" sh -c 'find /tmp/az -type f | wc -l')
docker exec "$N-azurite" sh -c '! grep -rlq -e secret-marker-for-the-encryption-check -e "PO 4500777" /tmp/az' \
  || fail "readable text is in the storage account"
[ "$stored" -gt 0 ] || fail "nothing was stored, so the search proves nothing"
echo "ok: nothing readable is in the storage account ($stored files searched)"

# damage, as an attacker on the server or a mistake could: the repository's config deleted
[ "$(admin DELETE /restic/config)" = 202 ] || fail "the config could not be deleted"
docker exec "$N-app" python /checks/azure.py damaged || fail "a damage check failed"
[ "$(admin HEAD /restic/config)" = 404 ] || fail "a new repository was started over the damaged one"
echo "ok: no new repository was started over the damaged one"
echo "All Azure backup checks passed."
