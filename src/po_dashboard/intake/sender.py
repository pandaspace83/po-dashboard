"""Did this message really come from inside the company? (DEC-92, DEC-101 (3), DEC-115 (1).)

A From line can be typed by anyone. Microsoft 365 marks each message it delivers with how the sender was known:
`X-MS-Exchange-Organization-AuthAs: Internal` for someone signed in to the same organisation, `Anonymous` for mail from
outside, spoofed "internal" mail included. Exchange removes such headers from mail that arrives from outside. To be
safe if one ever slips through, every such header must say Internal: a second one that says anything else is a no. The
mark must also be a whole header line of its own: a stray line break inside another header cannot make one (DEF-083).

`None` means the mailbox's provider gives no such mark (Gmail, a folder): not proven, and not shown to be false."""

from __future__ import annotations

from email.parser import BytesParser

from po_dashboard.intake.text import RAW_HEADERS

MARK = "x-ms-exchange-organization-authas"
MOST_HEADER_BYTES = 512 * 1024


def proven_internal(raw: bytes, provider: str | None) -> bool | None:
    if provider != "graph":
        return None
    head = raw[:MOST_HEADER_BYTES]
    line_end = b"\r\n" if b"\r\n" in head else b"\n"
    whole = [x for x in head.split(line_end * 2, 1)[0].split(line_end) if x.lower().startswith(MARK.encode() + b":")]
    for end in (b"\r\n\r\n", b"\n\n"):
        head = head.split(end, 1)[0]
    try:
        headers = BytesParser(policy=RAW_HEADERS).parsebytes(head + b"\n\n", headersonly=True)
        marks = [str(value).strip().lower() for name, value in headers.items() if name.lower() == MARK]
    except Exception:  # hostile headers prove nothing
        return False
    return bool(marks) and len(marks) == len(whole) and all(mark == "internal" for mark in marks)
