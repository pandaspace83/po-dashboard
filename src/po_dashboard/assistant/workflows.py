"""The read step: what the records say about one part of a question (ARCHITECTURE §17.2, §17.6; DEC-64, DEC-69).

Fixed read functions only, through `RecordsBackend`. Every finding is a template's words with its figures copied from a
backend row, and each carries the records it came from. Nothing here asks the model, works out a status or a flag, or
writes anything. A record is found by an equal key or not at all (DEC-57, DEC-09). A draft is the fixed template of
`ledger/drafts` (DEC-40) filled from the line, for a person to copy; nothing is sent.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import Literal

from po_dashboard.assistant.backend import (
    AlertRow,
    CustomerOrder,
    EntryRow,
    ExceptionLevel,
    ExceptionRow,
    LineRow,
    OpenItemRow,
    PerformanceRow,
    PoStatus,
    RecordsBackend,
    Show,
    Uploads,
)
from po_dashboard.assistant.contracts import (
    Draft,
    Evidence,
    Finding,
    Identifiers,
    Intent,
    Level,
    Side,
    SourceKind,
    SourceRef,
    WorkflowRequest,
    WorkflowResult,
)
from po_dashboard.customers.keys import name_key
from po_dashboard.display import day
from po_dashboard.ledger import drafts as templates
from po_dashboard.ledger.expected import Expectation
from po_dashboard.ledger.reports import OpenItem

MAX_FINDINGS = 10  # a summary shows this many lines; the headline still counts every one
K = SourceKind

_LATE = re.compile(r"\b(?:late|overdue|past due)\b", re.I)
_NO_ACK = re.compile(r"\b(?:no ack\w*|unacknowledged|not acknowledged|without (?:an )?ack\w*)\b", re.I)
_SLIPPED = re.compile(r"\b(?:slipped|slipping|moved|pushed)\b", re.I)
_NEEDS_UPDATE = re.compile(r"\b(?:needs? (?:an )?updat\w*|original po|differ\w*)\b", re.I)
_ATTENTION = re.compile(r"\b(?:attention|flagged|flags?|trouble|problems?|issues?)\b", re.I)
_EXCEPTIONS = re.compile(
    r"\b(?:exceptions?|reconcil\w*|discrepanc\w*|unbilled|mismatch\w*|duplicates?|invoices?|customers?)\b", re.I
)
_UPLOADS = re.compile(r"\b(?:uploads?|uploaded|coverage|covered|quickbooks)\b", re.I)
_CONFIRMED = re.compile(r"\bconfirmed\b", re.I)
_PRELIMINARY = re.compile(r"\bpreliminary\b", re.I)
# The Phase 5 queue (DEC-77 (4)): "alerts" and "follow-ups" on the purchasing side. "Preliminary" and "confirmed" are
# the reconciliation's levels (DEC-59), so with either of those words "alerts" means the customer side.
_ALERTS = re.compile(r"\b(?:alerts?|follow[- ]?ups?|to[- ]?do)\b", re.I)
_ALERT_STATES: dict[str, re.Pattern[str]] = {
    "contacted": re.compile(r"\bcontacted\b", re.I),
    "snoozed": re.compile(r"\bsnoozed?\b", re.I),
    "dismissed": re.compile(r"\bdismiss\w*\b", re.I),
}
# What a vendor said or wrote is in the email's text, which v1 does not search (DEC-74, DEC-77 (5)).
_WORDING = re.compile(
    r"\b(?:say|says|said|saying|wrote|written|mention\w*|told|tell us|the email|their email|"
    r"reason (?:given|they gave))\b",
    re.I,
)
NO_TEXT_SEARCH = (
    "Searching the text of emails is not available yet (PO Dashboard 2.0). Each email a record came from is linked "
    "here; open it to read what the vendor wrote."
)
_CLOSED = re.compile(r"\b(?:closed|cancelled|finished|complete[d]?)\b", re.I)
# How a vendor does over time (OPEN-31): read from ledger/performance, never worked out here. "Doing" and the like count
# only when the question names a vendor ("How is Acme Fasteners doing?").
_PERFORMANCE = re.compile(r"\b(?:perform\w*|on[- ]time|reliab\w*|track record|scorecards?)\b", re.I)
_DOING = re.compile(r"\b(?:doing|how good|how well|how bad(?:ly)?)\b", re.I)
PERFORMANCE_LIMIT = (
    "Vendor performance covers all time. On time means finished by the first promised date; a date the vendor moved "
    "later does not count."
)

_SHOW_WORDS: dict[Show, str] = {
    "all": "open",
    "attention": "open and need attention",
    "late": "late",
    "no_ack": "without an acknowledgement",
    "slipped": "with a slipped promised date",
    "needs_update": "needing the original PO updated",
}

NO_CONTACT = "no contact on file: add one on the Vendors page"
_INVOICE_WORD = re.compile(r"\binvoic\w*\b", re.I)


def _money(value: Decimal) -> str:
    return f"{value:,.2f}"


def _qty(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def _po(po: PoStatus) -> SourceRef:
    return SourceRef(kind=K.PO, key=po.po_number)


def _line_ref(po_number: str, line: LineRow) -> SourceRef:
    return SourceRef(kind=K.PO_LINE, key=po_number, line_no=line.line_no)


def _order_ref(order: CustomerOrder) -> SourceRef:
    return SourceRef(kind=K.CUSTOMER_PO, key=order.number, customer=order.customer)


# ---------------------------------------------------------------------------------------------------------------------
# Findings: the records, in a template's words


def _line_words(po_number: str, line: LineRow) -> str:
    text = f"{po_number} line {line.line_no}, {line.item}: {line.status}"
    if not line.done:
        text += f", {_qty(line.open_qty)} of {_qty(line.ordered)} {line.unit} open"
        if line.expected:
            text += f", expected {day(line.expected)}"
    if line.flags:
        text += f". Flagged: {', '.join(line.flags)}"
    if line.next_step:
        text += f". Next step: {line.next_step}"
    return text + "."


def _email_ref(po_number: str, entry: EntryRow) -> SourceRef | None:
    if entry.email_id is None or entry.email_received is None:
        return None
    key = f"for {po_number} {entry.kind}, received {day(entry.email_received)}"
    return SourceRef(kind=K.EMAIL, key=key, record_id=entry.email_id)


def _entry_finding(po: PoStatus, entry: EntryRow) -> Finding:
    """An accepted entry, and a link to the email it came from (DEC-69): no model and no search involved."""
    text = f"{po.po_number}: {entry.label} accepted {day(entry.accepted)}"
    email = _email_ref(po.po_number, entry)
    if email is not None:
        text += f", from the email received {day(entry.email_received)}"
    else:
        text += ", entered by hand"
    return Finding(text=text + ".", sources=(_po(po),) if email is None else (_po(po), email))


def _alert_finding(alert: AlertRow) -> Finding:
    where = f"{alert.po_number} line {alert.line_no}" if alert.line_no else f"{alert.po_number} (whole PO)"
    ref = (
        SourceRef(kind=K.PO_LINE, key=alert.po_number, line_no=alert.line_no)
        if alert.line_no
        else SourceRef(kind=K.PO, key=alert.po_number)
    )
    return Finding(text=f"Follow-up for {where}, {alert.vendor}: {alert.title}, {alert.state_words}.", sources=(ref,))


def _po_findings(po: PoStatus) -> tuple[list[Finding], list[str]]:
    sent = f" (sent {day(po.date_sent)})" if po.date_sent else ""
    open_lines = sum(not line.done for line in po.lines)
    head = Finding(
        text=f"{po.po_number} to {po.vendor}{sent} is {po.status}: {open_lines} of {_plural(len(po.lines), 'line')} "
        "open.",
        sources=(_po(po),),
    )
    lines = [
        Finding(text=_line_words(po.po_number, line), sources=(_line_ref(po.po_number, line),)) for line in po.lines
    ]
    conflicts = [
        f"{po.po_number} line {line.line_no}: the vendor confirmed a different quantity than the PO orders, so the "
        "original PO and the vendor's document disagree."
        for line in po.lines
        if line.needs_update
    ]
    return [head, *lines, *(_entry_finding(po, e) for e in po.entries)], conflicts


def _open_item_finding(row: OpenItemRow) -> Finding:
    return Finding(text=_line_words(row.po_number, row), sources=(_line_ref(row.po_number, row),))


def _order_findings(order: CustomerOrder) -> list[Finding]:
    text = f"Customer PO {order.number} ({order.customer}), revision {order.revision}, {order.currency} "
    text += f"{_money(order.total)}"
    if order.invoiced is not None:
        text += f"; invoiced {_money(order.invoiced)}"
    if order.remaining is not None:
        text += f", remaining {_money(order.remaining)}"
    text += f". Reconciliation: {order.status_words}."
    if order.invoices:
        text += f" Sales invoices: {', '.join(order.invoices)}."
    if order.pending_revision:
        text += " A newer revision is waiting for a person to accept it."
    return [Finding(text=text, sources=(_order_ref(order),))]


def _exception_finding(row: ExceptionRow) -> Finding:
    level = Level.CONFIRMED if row.level == "confirmed" else Level.PRELIMINARY
    text = f"{row.label}: {row.message}"
    if row.amount is not None:
        text += f" Difference {_money(row.amount)}."
    sources: list[SourceRef] = []
    if row.customer_po:
        sources.append(SourceRef(kind=K.CUSTOMER_PO, key=row.customer_po, customer=row.customer))
    if row.invoice:
        sources.append(SourceRef(kind=K.SALES_INVOICE, key=row.invoice))
    if not sources and row.customer:
        sources.append(SourceRef(kind=K.CUSTOMER, key=row.customer))
    if not sources:
        sources.append(SourceRef(kind=K.CUSTOMER, key="unnamed customer"))
    return Finding(text=text, level=level, sources=tuple(sources))


def _same(a: str | None, b: str) -> bool:
    return a is not None and name_key(a) == name_key(b)


def _upload_limits(uploads: Uploads, orders: list[CustomerOrder], today: date) -> list[str]:
    """Customer-side answers name the latest upload and the days the uploads cover (DEC-69)."""
    latest = uploads.latest
    if latest is None:
        return ["No QuickBooks sales upload has been made, so no invoice can be matched to a customer PO."]
    out = [f"The latest QuickBooks upload is {latest.file_name}, uploaded {day(latest.uploaded)}."]
    covered = uploads.covered
    if covered:
        out[0] += " The uploads together cover " + ", ".join(f"{day(a)} to {day(b)}" for a, b in covered) + "."
    gaps = [g for o in orders if o.po_date and (g := uploads.first_gap(o.po_date, today))]
    if gaps:
        first = min(gaps)
        out.append(f"No upload covers {day(first[0])} to {day(first[1])}, so invoices from those days may be missing.")
    return out


# ---------------------------------------------------------------------------------------------------------------------
# ASK and SUMMARIZE


class _Gathered:
    def __init__(self) -> None:
        self.findings: dict[str, Finding] = {}  # by text, so a record asked about twice is told once
        self.missing: list[str] = []
        self.conflicts: list[str] = []
        self.limits: list[str] = []
        self.orders: list[CustomerOrder] = []
        self.customer_side = False

    def add(self, *found: Finding) -> None:
        for finding in found:
            self.findings.setdefault(finding.text, finding)

    def result(self, intent: Literal[Intent.ASK, Intent.SUMMARIZE]) -> WorkflowResult:
        evidence = Evidence(
            findings=tuple(self.findings.values()),
            missing=tuple(dict.fromkeys(self.missing)),
            conflicts=tuple(dict.fromkeys(self.conflicts)),
            limits=tuple(dict.fromkeys(self.limits)),
        )
        return WorkflowResult(intent=intent, evidence=evidence)


def _orders_named(ids: Identifiers, backend: RecordsBackend, got: _Gathered) -> None:
    for number in ids.customer_po_numbers:
        found: list[CustomerOrder] = []
        if ids.customers:
            for customer in ids.customers:
                found += backend.customer_orders(number=number, customer=customer)
        else:
            found = backend.customer_orders(number=number)
        if not found:
            who = f" for {', '.join(ids.customers)}" if ids.customers else ""
            got.missing.append(f"Customer PO {number}{who} is not in the records.")
            continue
        if len({name_key(o.customer) for o in found}) > 1:
            got.limits.append(f"Customer PO {number} belongs to more than one customer; each is shown.")
        for order in found:
            _add_order(order, backend, got)


def _add_order(order: CustomerOrder, backend: RecordsBackend, got: _Gathered) -> None:
    got.customer_side = True
    got.orders.append(order)
    got.add(*_order_findings(order))
    exceptions = [
        e
        for e in backend.exceptions(customer_po=order.number)
        if e.customer is None or _same(e.customer, order.customer)
    ]
    got.add(*(_exception_finding(e) for e in sorted(exceptions, key=lambda e: e.level != "confirmed")))
    if order.pending_revision:
        got.limits.append(
            f"Customer PO {order.number} has a newer revision waiting for a person; this is the accepted one."
        )


def _invoices_named(ids: Identifiers, backend: RecordsBackend, got: _Gathered) -> None:
    for number in ids.invoice_numbers:
        orders = [o for o in backend.customer_orders() if number in o.invoices]
        exceptions = [e for e in backend.exceptions() if e.invoice == number]
        if not orders and not exceptions:
            got.missing.append(f"Sales invoice {number} is not in the records.")
            continue
        got.customer_side = True
        invoice = SourceRef(kind=K.SALES_INVOICE, key=number)
        for order in orders:
            got.add(Finding(
                text=f"Sales invoice {number} is matched to customer PO {order.number} ({order.customer}).",
                sources=(invoice, _order_ref(order)),
            ))  # fmt: skip
            _add_order(order, backend, got)
        got.add(*(_exception_finding(e) for e in sorted(exceptions, key=lambda e: e.level != "confirmed")))


def _vendors_named(ids: Identifiers, backend: RecordsBackend, got: _Gathered) -> None:
    for name in ids.vendors:
        rows = backend.open_items(vendor=name)
        if not rows:
            got.missing.append(f"No open lines were found for vendor {name}.")
            continue
        vendor = SourceRef(kind=K.VENDOR, key=rows[0].vendor)
        got.add(Finding(text=f"{rows[0].vendor} has {_plural(len(rows), 'open line')}.", sources=(vendor,)))
        got.add(*(_open_item_finding(r) for r in rows[:MAX_FINDINGS]))
        if len(rows) > MAX_FINDINGS:
            got.limits.append(f"Showing the first {MAX_FINDINGS} of {len(rows)} open lines.")


def _performance_finding(row: PerformanceRow) -> Finding:
    said = " ".join(f"{label}: {value}." for label, value in row.words)
    return Finding(text=f"{row.vendor}, over all time. {said}", sources=(SourceRef(kind=K.VENDOR, key=row.vendor),))


def _performance(ids: Identifiers, backend: RecordsBackend, got: _Gathered) -> None:
    """The measures for each vendor named, or for every vendor with something to count (OPEN-31, DEC-77 (2))."""
    got.limits.append(PERFORMANCE_LIMIT)
    if ids.vendors:
        for name in ids.vendors:
            rows = backend.vendor_performance(name)
            if not rows:
                got.missing.append(f"Vendor {name} is not in the records.")
            got.add(*(_performance_finding(r) for r in rows))
        return
    rows = [r for r in backend.vendor_performance() if not r.measured.empty]
    if not rows:
        got.missing.append("No vendor has anything to measure yet: no line is due, finished or acknowledged.")
        return
    got.add(*(_performance_finding(r) for r in rows[:MAX_FINDINGS]))
    if len(rows) > MAX_FINDINGS:
        got.limits.append(f"Showing the first {MAX_FINDINGS} of {len(rows)} vendors; ask about one by name.")


def _customers_named(ids: Identifiers, backend: RecordsBackend, got: _Gathered) -> None:
    for name in ids.customers:
        if ids.customer_po_numbers:
            continue  # the customer narrowed a customer PO, which is read above
        orders = backend.customer_orders(customer=name)
        exceptions = backend.exceptions(customer=name)
        if not orders and not exceptions:
            got.missing.append(f"No customer POs or exceptions were found for customer {name}.")
            continue
        for order in orders:
            _add_order(order, backend, got)
        got.add(*(_exception_finding(e) for e in sorted(exceptions, key=lambda e: e.level != "confirmed")))
        got.customer_side = True


def _by_words(words: str, side: Side | None, backend: RecordsBackend, got: _Gathered, summarize: bool) -> None:
    """A question that names no record: an overview of what the backend already flags."""
    if _CLOSED.search(words) and not _LATE.search(words):
        got.missing.append(
            "Closed and cancelled POs are not listed: the assistant reads open items, customer POs, exceptions and "
            "uploads."
        )
        return
    levels = bool(_CONFIRMED.search(words) or _PRELIMINARY.search(words))  # exception levels: customer side only
    customer = side is Side.CUSTOMER or (
        side is None and (_EXCEPTIONS.search(words) or levels) and not _LATE.search(words)
    )
    if _UPLOADS.search(words) and not _EXCEPTIONS.search(words.replace("quickbooks", "")):
        uploads = backend.uploads()
        if not uploads.uploads:
            got.missing.append("No QuickBooks sales upload has been made.")
            return
        for u in uploads.uploads:
            period = f", covering {day(u.period_from)} to {day(u.period_to)}" if u.period_from and u.period_to else ""
            ref = SourceRef(
                kind=K.UPLOAD,
                key=u.file_name,
                period=(u.period_from, u.period_to) if u.period_from and u.period_to else None,
            )
            got.add(Finding(text=f"{u.file_name}, uploaded {day(u.uploaded)}{period}.", sources=(ref,)))
        got.limits += _upload_limits(uploads, [], backend.as_of())[:1]
        return
    if customer:
        level: ExceptionLevel | None = None
        if _CONFIRMED.search(words) and not _PRELIMINARY.search(words):
            level = "confirmed"
        elif _PRELIMINARY.search(words) and not _CONFIRMED.search(words):
            level = "preliminary"
        rows = sorted(backend.exceptions(level=level), key=lambda e: e.level != "confirmed")
        if not rows:
            got.missing.append(
                "No reconciliation exceptions are recorded" + (f" at the {level} level." if level else ".")
            )
            got.customer_side = True
            return
        got.customer_side = True
        confirmed = sum(r.level == "confirmed" for r in rows)
        sources = tuple(dict.fromkeys(s for r in rows for s in _exception_finding(r).sources))
        got.add(Finding(
            text=f"{_plural(len(rows), 'reconciliation exception')}: {confirmed} confirmed, "
            f"{len(rows) - confirmed} preliminary.",
            sources=sources,
        ))  # fmt: skip
        got.add(*(_exception_finding(r) for r in rows[:MAX_FINDINGS]))
        if len(rows) > MAX_FINDINGS:
            got.limits.append(f"Showing the first {MAX_FINDINGS} of {len(rows)} exceptions.")
        return
    show: Show | None = None
    if _LATE.search(words):
        show = "late"
    elif _NO_ACK.search(words):
        show = "no_ack"
    elif _SLIPPED.search(words):
        show = "slipped"
    elif _NEEDS_UPDATE.search(words):
        show = "needs_update"
    elif _ALERTS.search(words):
        _alerts(words, None, backend, got)  # "list the follow-ups": the Phase 5 queue, unless a flag is named
        return
    elif _ATTENTION.search(words):
        show = "attention"
    elif summarize:
        show = "all"
    if show is None:
        got.missing.append(
            "Name a PO, customer PO, invoice, vendor or customer, or ask for a summary of what is late, open or "
            "flagged."
        )
        return
    rows_open = backend.open_items(show=show)
    if not rows_open:
        got.missing.append("No open lines match that in the records.")
        return
    pos = tuple(dict.fromkeys(SourceRef(kind=K.PO, key=r.po_number) for r in rows_open))
    late = sum(r.late for r in rows_open)
    word = _SHOW_WORDS[show]
    verb = "is" if len(rows_open) == 1 else "are"
    head = f"{_plural(len(rows_open), 'line')} on {_plural(len(pos), 'PO')} {verb} {word}"
    got.add(Finding(text=head + (f"; {late} past the expected date." if late and show != "late" else "."), sources=pos))
    got.add(*(_open_item_finding(r) for r in rows_open[:MAX_FINDINGS]))
    if len(rows_open) > MAX_FINDINGS:
        got.limits.append(f"Showing the first {MAX_FINDINGS} of {len(rows_open)} lines.")


def _alerts(words: str, vendor: str | None, backend: RecordsBackend, got: _Gathered) -> None:
    """The Follow-ups queue (Phase 5): what is to do, or what is contacted, snoozed or dismissed when the words say
    so."""
    wanted = [state for state, pattern in _ALERT_STATES.items() if pattern.search(words)] or ["open"]
    rows = [a for a in backend.alerts(vendor) if a.state in wanted]
    named = " or ".join("to do" if w == "open" else w for w in wanted)
    if not rows:
        got.missing.append(f"No follow-up alerts are {named}" + (f" for {vendor}." if vendor else "."))
        return
    pos = tuple(dict.fromkeys(SourceRef(kind=K.PO, key=a.po_number) for a in rows))
    head = f"{_plural(len(rows), 'follow-up alert')} {'is' if len(rows) == 1 else 'are'} {named}"
    got.add(Finding(text=head + (f" for {vendor}." if vendor else "."), sources=pos))
    got.add(*(_alert_finding(a) for a in rows[:MAX_FINDINGS]))
    if len(rows) > MAX_FINDINGS:
        got.limits.append(f"Showing the first {MAX_FINDINGS} of {len(rows)} alerts; Follow-ups has them all.")


def _ask(
    request: WorkflowRequest, backend: RecordsBackend, intent: Literal[Intent.ASK, Intent.SUMMARIZE]
) -> WorkflowResult:
    ids, words = request.part.identifiers, request.part.words
    got = _Gathered()
    records = ids.po_numbers or ids.customer_po_numbers or ids.invoice_numbers or ids.customers
    asks_performance = bool(_PERFORMANCE.search(words) or (ids.vendors and _DOING.search(words)))
    if asks_performance and not records and ids.side is not Side.CUSTOMER:
        _performance(ids, backend, got)  # "How is Acme Fasteners doing?": the vendor's measures, not its open lines
        return got.result(intent)
    levels = _PRELIMINARY.search(words) or _CONFIRMED.search(words)
    if ids.vendors and not records and _ALERTS.search(words) and not levels and ids.side is not Side.CUSTOMER:
        for vendor in ids.vendors:  # "What follow-ups does Acme Fasteners have?": its alerts, not its open lines
            _alerts(words, vendor, backend, got)
        return got.result(intent)
    wording = bool(_WORDING.search(words))
    for number in ids.po_numbers:
        po = backend.po_status(number)
        if po is None:
            got.missing.append(f"{number} is not in the records.")
            continue
        findings, conflicts = _po_findings(po)
        got.add(*findings)
        got.conflicts += conflicts
        got.add(*(_alert_finding(a) for a in backend.alerts() if a.po_number == po.po_number))
    if wording and ids.side is not Side.CUSTOMER:
        got.limits.append(NO_TEXT_SEARCH)
        if not ids.po_numbers:
            got.missing.append("Name the PO, and each email its accepted records came from is linked.")
    _orders_named(ids, backend, got)
    _invoices_named(ids, backend, got)
    _vendors_named(ids, backend, got)
    _customers_named(ids, backend, got)
    if ids.named:
        if ids.dates:
            got.limits.append("The question names a date; the assistant does not narrow answers by date yet.")
    else:
        _by_words(words, ids.side, backend, got, summarize=intent is Intent.SUMMARIZE)
    if got.customer_side:
        got.limits += _upload_limits(backend.uploads(), got.orders, backend.as_of())
    return got.result(intent)


# ---------------------------------------------------------------------------------------------------------------------
# DRAFT: the fixed templates of ledger/drafts, filled from a line, for a person to copy (DEC-40)


def _open_item(po: PoStatus, line: LineRow) -> OpenItem:
    expectation = Expectation(
        promised=line.promised, eta=line.eta, expected=line.expected,
        source="shipment" if line.eta else ("promised" if line.promised else None), days_late=line.days_late,
    )  # fmt: skip
    return OpenItem(
        po_id=0, po_number=po.po_number, vendor=po.vendor, line_no=line.line_no, item=line.item,
        description=line.description, customer="", unit=line.unit, ordered=line.ordered, open_qty=line.open_qty,
        status=line.status, expectation=expectation, slipped=line.slipped, no_ack=line.no_ack,
        needs_update=line.needs_update, last_activity=None,
    )  # fmt: skip


def _po_numbers_for_draft(request: WorkflowRequest, backend: RecordsBackend, missing: list[str]) -> list[str]:
    ids = request.part.identifiers
    numbers = list(ids.po_numbers)
    for vendor in ids.vendors:
        rows = backend.open_items(vendor=vendor)
        if not rows:
            missing.append(f"No open lines were found for vendor {vendor}.")
        numbers += [r.po_number for r in rows]
    if not numbers and request.earlier:  # "why is PO-1005 late? Draft a note to the vendor": the ASK's records
        for finding in request.earlier.findings:
            for source in finding.sources:
                if source.kind in (K.PO, K.PO_LINE):
                    numbers.append(source.key)
    return list(dict.fromkeys(numbers))


def _facts(po: PoStatus, line: LineRow | None) -> templates.DraftFacts:
    """What a template may use, all from the records: the vendor's contact, the date before a slip, the confirmed
    quantity (DEC-40, DEC-77 (6))."""
    previous = line.promised_history[-2] if line is not None and len(line.promised_history) > 1 else None
    return templates.DraftFacts(contact_name=po.vendor_contact_name, contact_email=po.vendor_contact,
                                previous_promised=previous, confirmed_qty=line.confirmed if line else None)  # fmt: skip


_Option = tuple[PoStatus, templates.Draft, SourceRef, str]  # the PO, the draft, what it cites, where it is about


def _options(po: PoStatus, invoice_first: bool) -> list[_Option]:
    """Every message the PO's records call for: one per flag on each open line, and one per invoice that differs."""
    by_line: list[_Option] = []
    for line in po.lines:
        if line.done or not line.next_step:
            continue
        where = f"{po.po_number} line {line.line_no}"
        by_line += [(po, d, _line_ref(po.po_number, line), where)
                    for d in templates.drafts_for(_open_item(po, line), _facts(po, line))]  # fmt: skip
    differences = [templates.InvoiceDifference(d.invoice, d.line_no, d.item, d.unit, d.kind, d.invoiced, d.on_po)
                   for d in po.invoice_differences]  # fmt: skip
    by_invoice: list[_Option] = []
    for number in dict.fromkeys(d.invoice for d in differences):
        own = [d for d in differences if d.invoice == number]
        by_invoice += [(po, d, _po(po), f"{po.po_number} invoice {number}")
                       for d in templates.invoice_drafts(po.po_number, own, _facts(po, None))]  # fmt: skip
    return by_invoice + by_line if invoice_first else by_line + by_invoice


def _draft(request: WorkflowRequest, backend: RecordsBackend) -> WorkflowResult:
    ids = request.part.identifiers
    missing: list[str] = []
    limits: list[str] = []
    if (ids.customer_po_numbers or ids.invoice_numbers or ids.customers) and not (ids.po_numbers or ids.vendors):
        missing.append(
            "Drafts to customers are not available yet: the fixed templates are follow-ups to vendors (DEC-40)."
        )
        return WorkflowResult(intent=Intent.DRAFT, evidence=Evidence(missing=tuple(missing)))
    numbers = _po_numbers_for_draft(request, backend, missing)
    if not numbers and not missing:
        missing.append("Say which PO or vendor the message is about.")
    about_invoice = bool(_INVOICE_WORD.search(request.part.words))
    options: list[_Option] = []
    for number in numbers:
        po = backend.po_status(number)
        if po is None:
            missing.append(f"{number} is not in the records.")
            continue
        found = _options(po, about_invoice)
        if not found:
            missing.append(
                f"{po.po_number} has no line that needs the vendor: nothing is late, unacknowledged, slipped, "
                "confirmed at another quantity or invoiced differently."
            )
        options += found
    if not options:
        return WorkflowResult(
            intent=Intent.DRAFT, evidence=Evidence(missing=tuple(dict.fromkeys(missing)), limits=tuple(limits))
        )
    po, made, source, where = options[0]
    if about_invoice and made.kind != "invoice":
        limits.append("No invoice on record differs from its PO here, so the first other message is drafted.")
    limits += [f"{where} also needs: {d.title.lower()}." for _, d, _, w in options[1:] if w == where]
    others = list(dict.fromkeys(w for _, _, _, w in options[1:] if w != where))
    if others:
        limits.append("Other lines also need a message: " + ", ".join(others) + ". Ask about each PO to draft those.")
    unfilled = () if made.has_contact else (NO_CONTACT,)
    draft = Draft(to=po.vendor_contact if made.has_contact else None, subject=made.subject, body=made.body,
                  unfilled=unfilled)  # fmt: skip
    finding = Finding(text=f"{made.title} ({where}, {po.vendor}).", sources=(source,))
    evidence = Evidence(findings=(finding,), missing=tuple(dict.fromkeys(missing)), limits=tuple(dict.fromkeys(limits)))
    return WorkflowResult(intent=Intent.DRAFT, evidence=evidence, draft=draft)


# ---------------------------------------------------------------------------------------------------------------------


def read(request: WorkflowRequest, backend: RecordsBackend) -> WorkflowResult:
    """What the records say for one part: findings with their sources, and what is missing, in conflict or not covered.
    Reads only; the `RecordsBackend` has no method that writes."""
    if request.intent is Intent.DRAFT:
        return _draft(request, backend)
    return _ask(request, backend, request.intent)
