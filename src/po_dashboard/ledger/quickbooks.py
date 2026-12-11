"""The QuickBooks starting load (DEC-46, PD-1.10a): open POs from QuickBooks' "Open POs" report, as exported.

The report is grouped by item: a heading row names the item, then its PO lines, then a "Total" row. A row with a PO
number (`Num`) is a line, unless its item is a charge (Shipping and Freight, and more names in the `po_charge_items`
setting: DEC-55), which would never close and is listed as skipped; every other row is skipped. Columns are found by
name. Reading never changes anything; `plan_load` says what would happen and `apply_load` does it, all or nothing.

QuickBooks also exports the report as "Open Purchase Orders Detail" (Reports > Purchases), which has no `Item`
column: each item is only a heading row, nested under its groups (`Inventory > Autosport > AS > <part number>`), and a
"Total <name>" row closes each group. Then the line's item is the innermost heading above it (the part number, as vendor
documents print it), and the line is a charge when any heading above it is a charge name (`Other Charges > Shipping >
UPS`). A "Total" row closes only the heading whose name it repeats, so an item whose name starts with "Total" is still
an item (owner, 2026-12-03).

What is not read, on purpose: `Other 1` (lead times typed by hand), `Print`, `Deliv Date`, `Due Date`, `P. O. #`,
`S. O. #`: dates and sending come from emails only (DEC-41, DEC-43).
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from sqlalchemy import func, select
from sqlalchemy import text as sql
from sqlalchemy.orm import Session

from po_dashboard.auth.service import audit
from po_dashboard.db.base import utcnow
from po_dashboard.db.ledger import POLine, PurchaseOrder
from po_dashboard.db.models import AppUser, AuditLog
from po_dashboard.db.types import Quantity
from po_dashboard.display import day
from po_dashboard.ledger import closing, events
from po_dashboard.ledger import orders as rules
from po_dashboard.ledger.errors import LedgerError, number, text, when
from po_dashboard.ledger.orders import RowError
from po_dashboard.ledger.sheets import SheetRejected, read_table
from po_dashboard.ledger.status import line_states
from po_dashboard.ledger.vendors import vendor_for_name

REQUIRED = ("date", "num", "source name", "item", "qty", "rcv'd", "amount")
REQUIRED_BY_HEADINGS = tuple(name for name in REQUIRED if name != "item")  # the "Detail" export: items are headings
OPTIONAL = ("memo", "name")
CURRENCY = "USD"  # the report has no currency; the owner's default (DEC-41)
UNIT = "EA"  # the report has no unit; the owner's default (DEC-46)
SIX_PLACES = Decimal("0.000001")
FOUR_PLACES = Decimal("0.0001")
NAME_DATE = re.compile(r"(?<!\d)(\d{2})(\d{2})(\d{2})(?!\d)")  # "Open POs 110526 Project": MMDDYY
NUMBER = re.compile(r"-?[\d,]*\.?\d+")
MAX_SHOWN = 200


class QuickBooksRejected(ValueError):
    """The file cannot be used at all. The message says why; own_format means it belongs on Import CSV or Excel."""

    def __init__(self, message: str, *, own_format: bool = False) -> None:
        super().__init__(message)
        self.own_format = own_format


def is_report(raw: bytes, filename: str | None) -> bool:
    """Whether the file is the QuickBooks Open POs report rather than the app's own import format, so a report
    uploaded on Import CSV or Excel can be shown as the QuickBooks load instead of being refused."""
    try:
        table = read_table(raw, filename)
    except SheetRejected:
        return False
    header = {cell.strip().lower() for cell in (table[0] if table else [])}
    return header.issuperset(REQUIRED_BY_HEADINGS) and not header.issuperset(rules.REQUIRED)


@dataclass
class QBLine:
    row: int
    line_no: int
    item: str
    memo: str | None
    customer: str | None
    qty: Decimal
    received: Decimal
    amount: Decimal
    price: Decimal
    rounded: bool


CHARGE_SETTING = "po_charge_items"
DEFAULT_CHARGES = "shipping,freight"  # rows that are charges, not goods (DEC-55)


def charge_names(db: Session) -> frozenset[str]:
    """The item names that are charges: the shared `setting` table's row if there is one, else the default. Read with
    plain SQL so purchasing code stays apart from the customer side (DEC-56)."""
    value = db.execute(sql("select value from setting where key = :key"), {"key": CHARGE_SETTING}).scalar()
    listed = value if isinstance(value, str) else DEFAULT_CHARGES
    return frozenset(part.strip().lower() for part in listed.split(",") if part.strip())


@dataclass(frozen=True)
class SkippedCharge:
    row: int
    po_number: str
    item: str


@dataclass
class QBOrder:
    po_number: str
    vendor_name: str
    vendor_id: int | None
    po_date: date
    lines: list[QBLine] = field(default_factory=list)


@dataclass
class LoadPlan:
    export_date: date | None
    create: list[QBOrder] = field(default_factory=list)
    waiting: list[QBOrder] = field(default_factory=list)  # the vendor is not in the app's vendor list yet
    existing: list[str] = field(default_factory=list)  # PO numbers already in the app: left alone
    problems: list[RowError] = field(default_factory=list)
    ignored_columns: list[str] = field(default_factory=list)
    skipped: list[SkippedCharge] = field(default_factory=list)  # charge rows: not goods, never a PO line (DEC-55)
    # Every PO number on the report (lower case) and the items it lists as open; no items for a PO with only charges.
    listed: dict[str, set[str]] = field(default_factory=dict)

    @property
    def lines_to_create(self) -> int:
        return sum(len(order.lines) for order in self.create)

    @property
    def rounded(self) -> list[tuple[QBOrder, QBLine]]:
        return [(order, line) for order in self.create for line in order.lines if line.rounded]

    @property
    def received(self) -> list[tuple[QBOrder, QBLine]]:
        return [(order, line) for order in self.create for line in order.lines if line.received > 0]

    @property
    def waiting_vendors(self) -> list[str]:
        return sorted({order.vendor_name for order in self.waiting}, key=str.lower)

    @property
    def ready(self) -> bool:
        return not self.problems and self.export_date is not None and bool(self.create)


def is_charge(item: str, charges: frozenset[str]) -> bool:
    """Whether a report row's item is a charge: its whole name, or the part before the first colon (a QuickBooks
    sub-item such as "Freight:Inbound"), is in the list, ignoring case."""
    name = item.strip().lower()
    return name in charges or name.split(":", 1)[0].strip() in charges


def export_date_from_name(filename: str | None) -> date | None:
    """The date in a name like "Open POs 110526 Project.CSV" (MMDDYY), or None."""
    for match in NAME_DATE.finditer(filename or ""):
        month, dom, year = (int(part) for part in match.groups())
        try:
            return date(2000 + year, month, dom)
        except ValueError:
            continue
    return None


def _amount(raw: str, field_name: str, *, positive: bool) -> Decimal:
    """A number as QuickBooks writes it: digits, maybe thousands commas, maybe a dollar sign."""
    cleaned = raw.strip().replace("$", "").replace(" ", "")
    if not cleaned or not NUMBER.fullmatch(cleaned):
        raise LedgerError(f"{field_name}: '{raw.strip()[:30]}' is not a number.")
    try:
        value = Decimal(cleaned.replace(",", ""))
    except InvalidOperation:
        raise LedgerError(f"{field_name}: '{raw.strip()[:30]}' is not a number.") from None
    if positive and value <= 0:
        raise LedgerError(f"{field_name} must be more than zero.")
    if value < 0:
        raise LedgerError(f"{field_name} cannot be negative.")
    return value


def unit_price(amount: Decimal, qty: Decimal) -> tuple[Decimal, bool]:
    """Amount ÷ Qty, exact when it fits six places; otherwise rounded to four places (the owner's choice, DEC-46)."""
    exact = amount / qty
    if exact == exact.quantize(SIX_PLACES):
        return exact.quantize(SIX_PLACES).normalize(), False
    return exact.quantize(FOUR_PLACES, rounding=ROUND_HALF_UP), True


def plan_load(db: Session, raw: bytes, filename: str | None, export_date: date | None = None) -> LoadPlan:
    """What the starting load would do with this file. Changes nothing. Raises QuickBooksRejected when the file is
    not a QuickBooks "Open POs" report at all."""
    try:
        table = read_table(raw, filename)
    except SheetRejected as problem:
        raise QuickBooksRejected(str(problem)) from None
    header = [cell.strip().lower() for cell in (table[0] if table else [])]
    by_headings = "item" not in header  # the "Open Purchase Orders Detail" export: the item is the heading above
    missing = [name for name in (REQUIRED_BY_HEADINGS if by_headings else REQUIRED) if name not in header]
    if missing and set(rules.REQUIRED).issubset(header):
        raise QuickBooksRejected(
            "This is a purchase order file in the app's own import format, not the QuickBooks report. "
            "Nothing was read. Import it on Import CSV or Excel.",
            own_format=True,
        )
    if missing:
        raise QuickBooksRejected(
            "This does not look like the QuickBooks Open POs report: it has no "
            + ", ".join(f"'{name}'" for name in missing)
            + " column. Export the report from QuickBooks as it is and upload that file."
        )
    where = {name: header.index(name) for name in REQUIRED + OPTIONAL if name in header}
    known = set(REQUIRED + OPTIONAL)
    plan = LoadPlan(
        export_date=export_date or export_date_from_name(filename),
        # Named as QuickBooks spells them, for the person reading the preview.
        ignored_columns=list(
            dict.fromkeys(cell.strip() for cell in table[0] if cell.strip() and cell.strip().lower() not in known)
        ),
    )

    def cell(cells: list[str], name: str) -> str:
        index = where.get(name)
        return cells[index].strip() if index is not None and index < len(cells) else ""

    charges = charge_names(db)
    found: dict[str, QBOrder] = {}
    headings: dict[int, str] = {}  # column -> the open heading in it, outermost first
    for row_number, cells in enumerate(table[1:], start=2):
        number_ = cell(cells, "num")
        if not number_:
            if by_headings:
                _follow_heading(cells, headings)
            continue  # an item heading, a "Total" row or a blank row
        path = [headings[column] for column in sorted(headings)]
        item = (path[-1] if path else "") if by_headings else cell(cells, "item")
        if is_charge(item, charges) or (by_headings and any(is_charge(part, charges) for part in path)):
            plan.skipped.append(SkippedCharge(row_number, number_[:64], item[:200]))
            continue
        try:
            line = _line(cells, cell, row_number, item)
            vendor_name = text(cell(cells, "source name"), "Source Name (the vendor)", longest=200, required=True) or ""
            po_date = when(cell(cells, "date"), "Date")
            if po_date is None:
                raise LedgerError("Date is empty.")
            number_ = text(number_, "Num (the PO number)", longest=64, required=True) or ""
        except LedgerError as problem:
            plan.problems.append(RowError(row_number, f"PO {number_[:20]}: {problem}"))
            continue
        name = cell(cells, "name")
        line.customer = name[:200] if name and name.lower() != vendor_name.lower() else None
        order = found.get(number_)
        if order is None:
            order = found[number_] = QBOrder(number_, vendor_name, None, po_date)
        elif order.vendor_name.lower() != vendor_name.lower() or order.po_date != po_date:
            plan.problems.append(RowError(row_number, f"PO {number_}: its rows disagree on the vendor or the date."))
            continue
        line.line_no = len(order.lines) + 1  # the report has no line numbers: the order the file lists them in
        order.lines.append(line)

    for number_, order in found.items():
        plan.listed[number_.lower()] = {item_key(line.item) for line in order.lines}
    for charge in plan.skipped:
        plan.listed.setdefault(charge.po_number.lower(), set())

    taken = {
        number_.lower()
        for number_ in db.scalars(
            select(PurchaseOrder.po_number).where(func.lower(PurchaseOrder.po_number).in_([n.lower() for n in found]))
        )
    }
    for number_, order in found.items():
        if number_.lower() in taken:
            plan.existing.append(number_)
            continue
        vendor = vendor_for_name(db, order.vendor_name)
        if vendor is None:
            plan.waiting.append(order)
        else:
            order.vendor_id = vendor.id
            plan.create.append(order)
    if not found and not plan.problems and not plan.skipped:
        plan.problems.append(RowError(None, "The file has no PO lines (no row has a Num)."))
    return plan


def _follow_heading(cells: list[str], headings: dict[int, str]) -> None:
    """Keep `headings` in step with a row that has no PO number: a heading opens a group in its column (closing any
    deeper ones); "Total <that heading>" closes it; a blank row changes nothing."""
    filled = [column for column, value in enumerate(cells) if value.strip()]
    if not filled:
        return
    column, label = filled[0], cells[filled[0]].strip()
    for deeper in [c for c in headings if c > column]:
        del headings[deeper]
    if label.lower() == "total" or label.lower() == f"total {headings.get(column, '')}".lower():
        headings.pop(column, None)
    else:
        headings[column] = label


def _line(cells: list[str], cell: Callable[[list[str], str], str], row_number: int, raw_item: str) -> QBLine:
    item = text(raw_item, "Item", longest=200, required=True) or ""
    memo = text(cell(cells, "memo"), "Memo", longest=2000, multiline=True)
    # Four places at most on a quantity, as for a typed one: more is refused, never rounded.
    qty = number(str(_amount(cell(cells, "qty"), "Qty", positive=True)), "Qty", Quantity, positive=True)
    received = _amount(cell(cells, "rcv'd") or "0", "Rcv'd", positive=False)
    amount = _amount(cell(cells, "amount"), "Amount", positive=False)
    if received > qty:
        raise LedgerError(f"Rcv'd ({received}) is more than Qty ({qty}).")
    price, rounded = unit_price(amount, qty)
    return QBLine(row_number, 0, item, memo, None, qty, received, amount, price, rounded)


@dataclass(frozen=True)
class LoadResult:
    created: list[str]
    lines: int
    waiting: int
    received_lines: int
    rounded_lines: int


def apply_load(
    db: Session, plan: LoadPlan, *, actor: AppUser | None = None, client_address: str | None = None
) -> LoadResult:
    """Create every PO in the plan, all or nothing. The caller commits; on any error it rolls back."""
    if plan.problems:
        raise LedgerError("The file has problems; nothing was created.")
    if plan.export_date is None:
        raise LedgerError("Give the date the report was exported, so the history can say which export it was.")
    exported = plan.export_date
    source_ref = f"{events.QUICKBOOKS_REF}{exported.isoformat()}"
    received_lines = rounded_lines = 0
    for order in plan.create:
        lines = [
            rules.LineInput(item=line.item, quantity=line.qty, unit=UNIT, unit_price=line.price, description=line.memo,
                            line_no=line.line_no, customer=line.customer)
            for line in order.lines
        ]  # fmt: skip
        created = rules.create_po(
            db, po_number=order.po_number, vendor_id=order.vendor_id, currency=CURRENCY, date_sent=None, buyer=None,
            lines=lines, source="quickbooks", actor=actor, client_address=client_address, po_date=order.po_date,
        )  # fmt: skip
        ids = {
            line_no: line_id
            for line_no, line_id in db.execute(select(POLine.line_no, POLine.id).where(POLine.po_id == created.id))
        }
        for line in order.lines:
            if line.rounded:
                rounded_lines += 1
                note = (
                    f"Unit price {line.price} worked out from the QuickBooks total {line.amount} ÷ {line.qty}, "
                    f"rounded (export of {day(exported)})"
                )
                audit(db, "line.price_rounded", actor, f"po_line:{ids[line.line_no]}", client_address,
                      after={"note": note, "total": str(line.amount), "qty": str(line.qty)})  # fmt: skip
        got = [events.ShipLineInput(ids[line.line_no], line.received) for line in order.lines if line.received > 0]
        if got:
            received_lines += len(got)
            events.record_shipment(db, created, got, actor=actor, client_address=client_address, source_ref=source_ref)
    audit(
        db, "quickbooks.load", actor, None, client_address,
        after={
            "export": exported.isoformat(), "created": len(plan.create), "lines": plan.lines_to_create,
            "waiting_for_vendor": len(plan.waiting), "already_in_app": len(plan.existing),
            "charge_rows_skipped": len(plan.skipped),
        },
    )  # fmt: skip
    return LoadResult([order.po_number for order in plan.create], plan.lines_to_create, len(plan.waiting),
                      received_lines, rounded_lines)  # fmt: skip


def item_key(item: str) -> str:
    """An item name as compared between the report and the app: case and runs of spaces are ignored."""
    return " ".join(item.split()).casefold()


def _short(key: str) -> str:
    """The name without QuickBooks' parent ("bolts:m8" -> "m8"), which a PO's own email may leave off."""
    return key.rsplit(":", 1)[-1].strip()


def _matched_lines(report_items: set[str], lines: list[POLine]) -> set[int] | None:
    """The ids of the app's lines that the report's items name, or None when any item names no line (DEF-058): then
    the report and the app disagree about this PO, and nothing on it is closed. A full name matches first; the name
    without its parent only when it is unique among the report's items for the PO and names one item in the app."""
    by_full: dict[str, list[POLine]] = {}
    by_short: dict[str, list[POLine]] = {}
    for line in lines:
        by_full.setdefault(item_key(line.item), []).append(line)
        by_short.setdefault(_short(item_key(line.item)), []).append(line)
    shorts = Counter(_short(item) for item in report_items)
    matched: set[int] = set()
    for item in report_items:
        found = by_full.get(item)
        if found is None and shorts[_short(item)] == 1:
            candidates = by_short.get(_short(item), [])
            if len({item_key(line.item) for line in candidates}) == 1:
                found = candidates
        if not found:
            return None
        matched.update(line.id for line in found)
    return matched


@dataclass(frozen=True)
class ClosedLine:
    po_id: int
    po_number: str
    line_no: int
    item: str


@dataclass
class CloseResult:
    note: str = ""
    closed: list[ClosedLine] = field(default_factory=list)
    unmatched: list[str] = field(default_factory=list)  # on the report, but an item on it names no line: left open

    @property
    def orders(self) -> int:
        return len({line.po_id for line in self.closed})


def close_missing(
    db: Session, plan: LoadPlan, *, actor: AppUser | None = None, client_address: str | None = None
) -> CloseResult:
    """Close every open line the report no longer lists (DEC-104). The caller commits.

    Nothing is closed from a file with a row that could not be read, or with no export date. A PO dated after the
    export is left alone: it could not have been on it."""
    now = utcnow()
    uploaded = now.astimezone()
    result = CloseResult(note=f"{closing.REPORT_NOTE}, {uploaded:%b} {uploaded.day}, {uploaded.year}")
    if plan.problems or plan.export_date is None or not plan.listed:
        return result
    states = line_states(db)
    by_po: dict[int, list[POLine]] = {}
    for line in db.scalars(select(POLine).order_by(POLine.po_id, POLine.line_no)):
        by_po.setdefault(line.po_id, []).append(line)
    for order in db.scalars(select(PurchaseOrder).order_by(PurchaseOrder.po_number)):
        lines = by_po.get(order.id, [])
        still_open = [line for line in lines if not states[line.id].status.done]
        dated = order.po_date or order.date_sent or order.created_at.astimezone().date()
        if not still_open or dated > plan.export_date:
            continue
        items = plan.listed.get(order.po_number.lower())
        if items is not None:
            if not items:
                continue
            matched = _matched_lines(items, lines)
            if matched is None:
                result.unmatched.append(order.po_number)
                continue
            still_open = [line for line in still_open if line.id not in matched]
        for line in still_open:
            line.closed_reason, line.closed_at, line.close_note = "received", now, result.note
            line.closed_by = actor.id if actor else None
            audit(db, "line.close", actor, f"po_line:{line.id}", client_address,
                  before={"status": states[line.id].status.value},
                  after={"closed": "quickbooks report", "reason": result.note,
                         "export": plan.export_date.isoformat()})  # fmt: skip
            result.closed.append(ClosedLine(order.id, order.po_number, line.line_no, line.item))
    db.flush()
    return result


REPORT_STALE_DAYS = 30  # owner, 2026-12-11
UPLOAD_ACTIONS = ("quickbooks.report", "quickbooks.load")


def record_upload(db: Session, plan: LoadPlan, actor: AppUser | None, client_address: str | None) -> None:
    """Remember that a readable report was uploaded, for the reminder. The caller commits."""
    if plan.problems:
        return
    audit(db, "quickbooks.report", actor, None, client_address,
          after={"export": plan.export_date.isoformat() if plan.export_date else None})  # fmt: skip


def report_reminder(db: Session, now: datetime | None = None) -> str | None:
    """A sentence for every page once the Open POs report has not been uploaded for 30 days. Said only when a report
    has been uploaded before: uploading is optional (DEC-88), and a site that never does is not nagged."""
    last = db.scalar(select(func.max(AuditLog.created_at)).where(AuditLog.action.in_(UPLOAD_ACTIONS)))
    if last is None:
        return None
    now = utcnow() if now is None else now
    days = (now - last).days
    if days < REPORT_STALE_DAYS:
        return None
    return (
        f"The QuickBooks Open POs report was last uploaded {days} days ago. "
        "Orders QuickBooks has closed stay open here until it is uploaded again."
    )
