"""PD-4.7 step 4: read the real vendor emails the owner has confirmed, one by one (DEC-13, DEC-78). Not a score.

The emails come as `.eml` files (Gmail: open the message, three dots, Download message), NOT through the Gmail
connection: the app is never run with the real mailbox connected (DEC-78), and the same pipeline reads a folder.

    uv run python scripts/real_mail_check.py MAIL_DIR --confirmed CONFIRMED.txt [--data-dir DIR]

MAIL_DIR holds the downloaded `.eml` files and lives in `real-docs/` (git-ignored) or another folder outside the repo.
CONFIRMED.txt lists, one per line, the file names the owner has named and confirmed (a line starting with # is a note).
Only those files are copied into the throwaway mailbox; any other `.eml` in MAIL_DIR is left alone and never opened.
Nothing is read until the owner has typed that list. The app's real model reads each one (about 2.5 minutes a
document on the build Mac, and only after the PD-4.7 run is over: the model does one thing at a time).

The report prints file names the owner chose, document kinds, states, flags and seconds, never any document text. The
data folder is kept, so the owner can open Review on it (the command is printed) and check each result by eye.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.config import Settings
from po_dashboard.db.ledger import PurchaseOrder
from po_dashboard.db.mail import Extraction, Mailbox, SourceDocument, SourceMessage
from po_dashboard.db.migrate import upgrade
from po_dashboard.extraction.runner import Extractor
from po_dashboard.intake.store import FileStore
from po_dashboard.models import llm
from po_dashboard.scheduler.scanner import Scanner

REPO = Path(__file__).resolve().parents[1]


def confirmed_names(listing: Path) -> list[str]:
    names = [line.strip() for line in listing.read_text(encoding="utf-8").splitlines()]
    names = [n for n in names if n and not n.startswith("#")]
    bad = [n for n in names if "/" in n or n.startswith(".") or not n.lower().endswith(".eml")]
    if bad:
        raise SystemExit(f"each line must be the name of an .eml file in the mail folder, not a path: {bad}")
    return list(dict.fromkeys(names))


def stage(mail_dir: Path, names: list[str]) -> Path:
    """A throwaway mailbox holding copies of the confirmed files only."""
    missing = [n for n in names if not (mail_dir / n).is_file()]
    if missing:
        raise SystemExit(f"not in the mail folder: {missing}")
    box = Path(tempfile.mkdtemp(prefix="po-real-mail-"))
    (box / "Inbox").mkdir()
    (box / "Sent Items").mkdir()
    for name in names:
        (box / "Inbox" / name).write_bytes((mail_dir / name).read_bytes())
    return box


def report(engine: object, names: list[str], mail_dir: Path) -> int:
    print("\nfile | document | state | type | review | PO | flags | seconds")
    problems = 0
    with Session(engine) as db:  # type: ignore[arg-type]
        numbers: dict[int, str] = dict(db.execute(select(PurchaseOrder.id, PurchaseOrder.po_number)).all())
        for name in names:
            digest = FileStore.digest((mail_dir / name).read_bytes())  # the message is stored under its content hash
            mid = db.scalar(select(SourceMessage.id).where(SourceMessage.content_hash == digest))
            rows = (
                db.execute(
                    select(SourceDocument.id, SourceDocument.kind, Extraction)
                    .join(Extraction, Extraction.document_id == SourceDocument.id)
                    .where(SourceDocument.message_id == mid)
                    .order_by(SourceDocument.id)
                ).all()
                if mid
                else []
            )
            if not rows:
                print(f"{name} | nothing read (not stored, or no document in it)")
                problems += 1
            for n, (_doc, kind, ex) in enumerate(rows, start=1):
                flags = sorted({f["flag"] for f in json.loads(ex.flags or "[]")}) if ex.flags else []
                secs = f"{ex.seconds:.0f}" if ex.seconds else "-"
                po = numbers.get(ex.po_id, "-")
                print(f"{name} | {n}:{kind} | {ex.state} | {ex.doc_type or '-'} | {ex.review_state or '-'} | {po} | "
                      f"{', '.join(flags) or '-'} | {secs}" + (f" | {ex.last_error}" if ex.last_error else ""))
                problems += ex.state != "done"
    print(f"\n{len(names)} confirmed email(s); {problems} that did not finish. A check, not a score: open Review and "
          "compare each result with the email by eye.")
    return 1 if problems else 0


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mail_dir", type=Path)
    p.add_argument("--confirmed", type=Path, required=True)
    p.add_argument("--data-dir", type=Path, help="default: a new throwaway folder, kept")
    a = p.parse_args()
    mail_dir = a.mail_dir.resolve()
    if REPO in (mail_dir, *mail_dir.parents) and (REPO / "real-docs") not in (mail_dir, *mail_dir.parents):
        raise SystemExit("keep real mail in real-docs/ (git-ignored) or a folder outside the repository")
    names = confirmed_names(a.confirmed)
    if not names:
        raise SystemExit("the confirmed list is empty: the owner names each email first (DEC-13)")
    box = stage(mail_dir, names)
    data = a.data_dir or Path(tempfile.mkdtemp(prefix="po-real-data-"))
    settings = Settings(data_dir=data)
    engine = upgrade(settings)
    with Session(engine) as db:
        db.add(Mailbox(address="purchasing@real-mail-check.invalid", provider="folder", location=str(box)))
        db.commit()
    store = FileStore(data / "originals")
    scan = Scanner(engine, store, model=settings.model).scan()
    print(f"scan: ran={scan.ran} errors={scan.errors}")
    extractor = Extractor(engine, store, settings, extract=llm.extract)
    start, n = time.time(), 0
    while (o := extractor.run_once()).kind != "idle":
        n += 1
        print(f"  extraction {n}: {o.kind} ({time.time() - start:.0f}s elapsed)", flush=True)
        if n > 200:
            break
    print(f"data folder: {data}   (open Review on it: PO_DASHBOARD_DATA={data} uv run po-dashboard serve)")
    sys.exit(report(engine, names, mail_dir))


if __name__ == "__main__":
    main()
