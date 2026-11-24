"""PD-4.7 step 4 (TC-AI-07): the real-mail check script reads only the emails the owner has confirmed. Made-up emails
from the golden set and a stub in place of the model: nothing real, no model."""

from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "data" / "golden"


def script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("real_mail_check", ROOT / "scripts" / "real_mail_check.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["real_mail_check"] = module
    spec.loader.exec_module(module)
    return module


def test_the_confirmed_list_is_names_only_comments_skipped_and_repeats_dropped(tmp_path: Path) -> None:
    listing = tmp_path / "ok.txt"
    listing.write_text("# owner, 11/24\na.eml\n\nb.eml\na.eml\n", encoding="utf-8")
    assert script().confirmed_names(listing) == ["a.eml", "b.eml"]
    for bad in ("../a.eml", "dir/a.eml", ".hidden.eml", "notes.txt"):
        listing.write_text(bad + "\n", encoding="utf-8")
        with pytest.raises(SystemExit):
            script().confirmed_names(listing)


def test_only_the_confirmed_files_are_copied_and_the_others_are_never_opened(tmp_path: Path) -> None:
    mail = tmp_path / "mail"
    mail.mkdir()
    for n in ("ack-01", "ack-02", "ack-03"):
        shutil.copy(GOLDEN / n / "document.eml", mail / f"{n}.eml")
    box = script().stage(mail, ["ack-02.eml"])
    assert sorted(p.name for p in (box / "Inbox").iterdir()) == ["ack-02.eml"]
    with pytest.raises(SystemExit):
        script().stage(mail, ["ack-99.eml"])  # not in the folder: refused, nothing copied


def test_an_empty_confirmed_list_runs_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "none.txt").write_text("# nobody yet\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["x", str(tmp_path), "--confirmed", str(tmp_path / "none.txt")])
    with pytest.raises(SystemExit, match="owner names each email first"):
        script().main()


def test_a_mail_folder_inside_the_repository_but_outside_real_docs_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "ok.txt").write_text("a.eml\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["x", str(ROOT / "tests"), "--confirmed", str(tmp_path / "ok.txt")])
    with pytest.raises(SystemExit, match="real-docs"):
        script().main()
