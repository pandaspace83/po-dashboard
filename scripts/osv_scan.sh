#!/usr/bin/env bash
# Known vulnerabilities in what the app ships (TC-SEC-08, ARCHITECTURE 18.9), with Google's OSV-Scanner:
#   1. the Python packages in uv.lock and the Go modules of the cloud server's Caddy (deploy/caddy/go.mod) and of restic
#      (deploy/restic/go.mod): any known vulnerability FAILS (exit 1);
#   2. with --image: the two images that ship (the app's and Caddy's), their Debian packages and binaries, reported by severity and by whether a fix is
#      published; with --image-strict (what CI uses, owner 2026-12-05) any issue with a published fix FAILS (exit 1).
# Accepted issues, each with a reason and an end date, are in osv-scanner.toml.
# What leaves this machine: package names and versions (public in uv.lock, go.mod and Debian) go to osv.dev; no code, no data.
# The scanner is an exact release, checked against the checksum written below before it runs.
#   scripts/osv_scan.sh [--image] [--image-strict]
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION=2.7.1
IMAGE_SCAN=0 STRICT=0
for a in "$@"; do
  case "$a" in --image) IMAGE_SCAN=1 ;; --image-strict) IMAGE_SCAN=1 STRICT=1 ;; *) echo "usage: osv_scan.sh [--image] [--image-strict]"; exit 2 ;; esac
done
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT

case "$(uname -s)_$(uname -m)" in
  Darwin_arm64) ASSET=osv-scanner_darwin_arm64 SUM=b22c02877a811c8f78956e8643efa554932b7378f590d13f8e97d4e9448a29f3 ;;
  Linux_x86_64) ASSET=osv-scanner_linux_amd64 SUM=fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8 ;;
  Linux_aarch64) ASSET=osv-scanner_linux_arm64 SUM=983d22fbad9724514e3fcc6acc83b5fa64c5ffa6b0d9f510028f22c1b223ff81 ;;
  *) echo "No pinned OSV-Scanner for this machine."; exit 2 ;;
esac
OSV="$T/osv-scanner"
curl -fsSL --retry 3 -o "$OSV" "https://github.com/google/osv-scanner/releases/download/v$VERSION/$ASSET"
got=$( (sha256sum "$OSV" 2>/dev/null || shasum -a 256 "$OSV") | cut -d' ' -f1)
[ "$got" = "$SUM" ] || { echo "STOP: the downloaded OSV-Scanner does not match its pinned checksum."; exit 1; }
chmod +x "$OSV"

echo "== The Python packages in uv.lock"
"$OSV" scan source --config osv-scanner.toml --lockfile uv.lock --format table --verbosity warn && echo "ok: no known vulnerability in uv.lock" \
  || { echo "FAIL: uv.lock has a package with a known vulnerability (above). Update it, or record why not in osv-scanner.toml."; exit 1; }

echo "== The Go modules in the cloud server's Caddy"
"$OSV" scan source --config osv-scanner.toml --lockfile deploy/caddy/go.mod --format table --verbosity warn && echo "ok: no known vulnerability in deploy/caddy/go.mod" \
  || { echo "FAIL: Caddy has a module with a known vulnerability (above). Update go.mod, or record why not in osv-scanner.toml."; exit 1; }

echo "== The Go modules restic is built with"
"$OSV" scan source --config osv-scanner.toml --lockfile deploy/restic/go.mod --format table --verbosity warn && echo "ok: no known vulnerability in deploy/restic/go.mod" \
  || { echo "FAIL: restic has a module with a known vulnerability (above). Update deploy/restic/go.mod, or record why not in osv-scanner.toml."; exit 1; }

[ "$IMAGE_SCAN" = 1 ] || exit 0
# scan_image <name> <folder to build>
scan_image() {
echo "== The $1 image"
docker build -q -t "po-dashboard-$1:osv-scan" "$2" >/dev/null || return 1
docker save "po-dashboard-$1:osv-scan" -o "$T/image.tar" || return 1
rm -f "$T/image.json" # a failed scan must not leave the other image's result to be read
"$OSV" scan image --config osv-scanner.toml --archive "$T/image.tar" --format json --output-file "$T/image.json" --verbosity error || true
python3 - "$T/image.json" "$STRICT" "$1" <<'PY'
import collections, json, os, sys
found, strict = json.load(open(sys.argv[1])), sys.argv[2] == "1"
by_band, fixable, where = collections.Counter(), collections.Counter(), collections.defaultdict(set)
def band(score: str) -> str:
    try:
        s = float(score)
    except ValueError:
        return "unscored"
    return "critical" if s >= 9 else "high" if s >= 7 else "medium" if s >= 4 else "low"
for result in found.get("results", []):
    source = result["source"]["path"]
    for p in result.get("packages", []):
        name, eco = p["package"]["name"], p["package"].get("ecosystem", "")
        severity = {i: g.get("max_severity", "") for g in p.get("groups", []) for i in g.get("ids", [])}
        for v in p.get("vulnerabilities", []):
            b = band(severity.get(v["id"], ""))
            by_band[b] += 1
            fixes = [e["fixed"] for a in v.get("affected", []) if a.get("package", {}).get("name") == name
                     and (not eco.startswith("Debian") or a["package"].get("ecosystem") == eco)
                     for r in a.get("ranges", []) for e in r.get("events", []) if "fixed" in e]
            if fixes:
                fixable[b] += 1
                where[f"{name} {p['package']['version']} ({eco or source})"].add(b)
order = ["critical", "high", "medium", "low", "unscored"]
lines = [f"Known vulnerabilities in the {sys.argv[3]} image: " + ", ".join(f"{by_band[b]} {b}" for b in order if by_band[b]),
         "Of those, a fix is published for: " + (", ".join(f"{fixable[b]} {b}" for b in order if fixable[b]) or "none")]
lines += [f"  - {k}: {', '.join(sorted(v, key=order.index))}" for k, v in sorted(where.items())]
print("\n".join(lines))
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
        out.write(f"### OSV-Scanner: the {sys.argv[3]} image\n\n" + "\n".join(lines) + "\n")
sys.exit(1 if strict and sum(fixable.values()) else 0)
PY
}
failed=0
scan_image app . || failed=1
scan_image caddy deploy/caddy || failed=1
exit "$failed"
