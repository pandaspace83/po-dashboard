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
