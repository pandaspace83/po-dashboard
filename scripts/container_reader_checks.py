"""Run inside the app container by scripts/container_check.sh (TC-OPS-14): the app reads through the reader container.
Synthetic bytes only. Prints `ok: ...` per check and exits non-zero on the first failure."""

from __future__ import annotations

import io
import random
import sys
import time
import zlib
from pathlib import Path

from po_dashboard.intake import worker
from po_dashboard.intake.text import NotReadable


def check(ok: bool, words: str) -> None:
    if not ok:
        print(f"FAIL: {words}")
        sys.exit(1)
    print(f"ok: {words}")


def pdf_bomb() -> bytes:
    bomb = zlib.compress(b"\0" * (400 * 1024 * 1024), 9)
    head = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
    head += b"3 0 obj<</Type/Page/Parent 2 0 R/Contents 4 0 R/MediaBox[0 0 612 792]>>endobj\n"
    head += b"4 0 obj<</Length " + str(len(bomb)).encode() + b"/Filter/FlateDecode>>stream\n"
    return head + bomb + b"\nendstream endobj\ntrailer<</Root 1 0 R>>\n%%EOF"


def slow_scan() -> bytes:
    from PIL import Image

    rng = random.Random(1)  # noqa: S311 - noise for a slow scan, not a secret
    image = Image.frombytes("L", (3000, 3000), bytes(rng.getrandbits(8) for _ in range(3000 * 3000)))
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def refused(action: object) -> str:
    try:
        action()  # type: ignore[operator]
    except Exception as problem:  # noqa: BLE001 - the kind is what is checked
        return type(problem).__name__
    return ""


check(worker.sandbox_present(), "the reader container passes its self-check, asked by the app")
check(worker.read_isolated("text", "a.txt", b"PO 4500123 qty 5").text.strip() == "PO 4500123 qty 5", "a text is read")
mail = worker.read_isolated("email", "m.eml", b"From: v@x.test\nSubject: Ack\n\nPO 4500123 confirmed\n").text
check("PO 4500123 confirmed" in mail, "an email is read")
check(refused(lambda: worker.read_isolated("pdf", "b.pdf", pdf_bomb())) == "NotReadable", "a PDF bomb is refused")
started = time.monotonic()
try:
    worker.read_isolated("image", "scan.png", slow_scan(), seconds=2)
    timed_out = False
except NotReadable as why:
    timed_out = "too long" in str(why)
check(timed_out and time.monotonic() - started < 15, "a reading past its time limit is stopped")
check(worker.read_isolated("text", "a.txt", b"next").text.strip() == "next", "the next document is read after a stop")
check(not Path("/run/reader/reader.sock").stat().st_mode & 0o007, "the socket is not open to other users")
print("All reader checks from the app passed.")
