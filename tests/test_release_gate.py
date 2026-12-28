"""The release workflow releases only a commit whose four checks passed, and the pilot's set-up keeps its fences
(security review before the first tag, 2026-12-11; TC-OPS-17, TC-OPS-22). Read as text: no workflow is run here."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


def _job_names(workflow: str) -> set[str]:
    return set(re.findall(r"^    name: ([^#\n]+?)\s*(?:#.*)?$", (WORKFLOWS / workflow).read_text(), re.MULTILINE))


def test_the_release_needs_every_check_that_main_needs() -> None:
    gate = (WORKFLOWS / "release.yml").read_text()
    names = _job_names("ci.yml") | _job_names("security.yml")
    assert names == {"macos", "linux", "workflows (zizmor)", "dependencies (OSV-Scanner)"}
    expected = ",".join(f"{name}=success" for name in sorted(names))
    assert f'grep -qx "{expected}"' in gate, "release.yml must wait for all four checks to pass"
    for name in names:
        assert f'.name == "{name}"' in gate
    assert "max_by(.started_at)" in gate, "the latest run of each check counts"


def test_the_base_images_are_pinned_by_digest() -> None:
    dockerfile = (ROOT / "Dockerfile").read_text()
    sources = re.findall(r"^FROM (\S+)", dockerfile, re.MULTILINE) + re.findall(r"COPY --from=(\S+/\S+)", dockerfile)
    outside = [s for s in sources if s not in {"build", "build-dev", "restic", "base"}]
    assert outside and all(re.search(r"@sha256:[0-9a-f]{64}$", s) for s in outside), outside
    assert "package-ecosystem: docker" in (ROOT / ".github" / "dependabot.yml").read_text()


def test_the_windows_side_keeps_wsl_to_one_account_and_off_windows_localhost() -> None:
    register = (ROOT / "deploy" / "windows" / "register-keep-wsl-task.ps1").read_text()
    check = (ROOT / "deploy" / "windows" / "check-after-restart.ps1").read_text()
    assert "localhostForwarding=false" in register and "networkingMode\\s*=\\s*mirrored" in register
    assert "Test-IsAdministrator" in register and "Test-IsAdministrator" in check
    assert "PortOpen 8000" in check and "wslinterop" in check
    assert "command -v cmd.exe" not in check, "a PATH without Windows programs proves nothing about interop"


def test_restic_is_built_from_its_checked_source_with_the_fixed_parts_and_cannot_update_itself() -> None:
    """TC-SEC-08, DEC-111 (5): restic talks to Azure, so it is built with Go's fixes and not taken as restic's binary.
    The source is the release, checked by the checksum restic publishes; self-update is left out."""
    dockerfile = (ROOT / "Dockerfile").read_text()
    stage = dockerfile[dockerfile.index("AS restic") : dockerfile.index("AS base")]
    go = re.search(r"^FROM golang:1\.27\.(\d+)-alpine@sha256:[0-9a-f]{64} AS restic$", dockerfile, re.MULTILINE)
    assert go and int(go.group(1)) >= 5, "Go's fixes of 2026-12-08 are in 1.27.5"
    assert "ARG RESTIC_SOURCE_SHA256=7def5bbe05e62640f7b030b865b6f304701fd876f7836f5a6a603b56e1f4e30a" in stage
    assert "sha256sum -c -" in stage and "releases/download/v${RESTIC_VERSION}/restic-${RESTIC_VERSION}.tar.gz" in stage
    assert "GOFLAGS=-mod=readonly" in stage and "go mod verify" in stage
    assert "COPY deploy/restic/go.mod deploy/restic/go.sum ./" in stage
    assert "-tags disable_grpc_modules " in stage and "selfupdate" not in stage
    gomod = (ROOT / "deploy" / "restic" / "go.mod").read_text()
    parts = dict(re.findall(r"^\s+(\S+) v(\d+\.\d+\.\d+)", gomod, re.MULTILINE))

    def at_least(name: str, version: str) -> bool:
        return tuple(map(int, parts[name].split("."))) >= tuple(map(int, version.split(".")))

    assert at_least("golang.org/x/net", "0.64.0") and at_least("github.com/pkg/sftp", "1.13.13")
    assert "directory: /deploy/restic" in (ROOT / ".github" / "dependabot.yml").read_text()
    assert "--lockfile deploy/restic/go.mod" in (ROOT / "scripts" / "osv_scan.sh").read_text()


def test_a_release_is_built_from_fresh_layers() -> None:
    """DEF-067: a Mac's old Docker cache once shipped Debian packages older than the ones CI scanned."""
    lines = (ROOT / "scripts" / "release_image.sh").read_text().splitlines()
    build = [ln for ln in lines if ln.startswith("docker build")]
    assert len(build) == 1 and "--pull" in build[0] and "--no-cache" in build[0], build

