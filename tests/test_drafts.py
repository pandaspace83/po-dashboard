"""Drafted follow-up messages (PD-5.3, REQ-FU-03, DEC-40): fixed templates, from the ledger, never sent."""

from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient

from po_dashboard.ledger import drafts, reports
from po_dashboard.ledger.expected import Expectation
from test_entries_web import NONE, ack, po  # noqa: F401
from test_gate import ORIGIN, env, new_client, post  # noqa: F401
from test_orders_web import client, make_vendor, order_form, place  # noqa: F401
from test_performance import book  # noqa: F401

LATER = date(2026, 12, 1)


def item(**over: object) -> reports.OpenItem:
    base: dict = dict(  # type: ignore[type-arg]
        po_id=1, po_number="PO-1", vendor="Acme", line_no=1, item="Bolt", description="", customer="", unit="ea",
        ordered=Decimal("10"), open_qty=Decimal("10"), status="Sent",
        expectation=Expectation(None, None, None, None, 0), slipped=False, no_ack=False, needs_update=False,
        last_activity=None,
    )  # fmt: skip
    base.update(over)
    return reports.OpenItem(**base)


FACTS = drafts.DraftFacts("Sam", "sam@acme.test", date(2026, 11, 10), Decimal("6"))


def test_a_line_with_no_flag_has_no_draft() -> None:
    assert drafts.drafts_for(item(), FACTS) == []


def test_a_late_draft_names_the_po_line_quantity_and_date() -> None:
    late = Expectation(date(2026, 11, 10), None, date(2026, 11, 10), "promised", 3)
    (d,) = drafts.drafts_for(item(expectation=late), FACTS)
    assert d.kind == "late" and d.to == "sam@acme.test" and d.has_contact
    assert "PO-1" in d.subject and "Hello Sam," in d.body
    assert "line 1, Bolt, 10 ea open" in d.body and "11/10/2026" in d.body


def test_each_flag_gets_its_own_draft() -> None:
    late = Expectation(date(2026, 11, 20), None, date(2026, 11, 20), "promised", 11)
    kinds = [d.kind for d in drafts.drafts_for(
        item(expectation=late, no_ack=True, slipped=True, needs_update=True), FACTS)]  # fmt: skip
    assert kinds == ["late", "no_ack", "slipped", "quantity"]


def test_the_slip_and_quantity_drafts_state_both_values() -> None:
    promised = Expectation(date(2026, 11, 20), None, date(2026, 11, 20), "promised", 0)
    slip, qty = drafts.drafts_for(item(expectation=promised, slipped=True, needs_update=True), FACTS)
    assert "from 11/10/2026 to 11/20/2026" in slip.body
    assert "states 6 ea" in qty.body and "We ordered 10 ea" in qty.body


def test_no_contact_is_said_and_the_body_is_still_given() -> None:
    (d,) = drafts.drafts_for(item(no_ack=True), drafts.DraftFacts(None, None, None, None))
    assert d.to == drafts.NO_CONTACT and not d.has_contact and d.body.startswith("Hello,")


def test_record_text_cannot_add_lines_to_the_message() -> None:
    (d,) = drafts.drafts_for(item(no_ack=True, item="Bolt\nBcc: x@evil.test"), FACTS)
    assert "Bolt Bcc: x@evil.test" in d.body and "\nBcc:" not in d.body


def test_the_draft_page_for_a_flagged_line(client: TestClient, po) -> None:  # noqa: ANN001
    post(client, f"/orders/{po[0]}/ack", ack(po, [("6", "", "2026-11-10"), NONE]))
    page = client.get(f"/reports/draft/{po[0]}/1")
    assert page.status_code == 200 and "DRAFT" in page.text and "Copy message" in page.text
    assert "no contact on file" in page.text or "@" in page.text
    assert "late" in page.text.lower()


def test_the_open_items_list_links_to_the_draft(client: TestClient, po) -> None:  # noqa: ANN001
    assert f"/reports/draft/{po[0]}/1" in client.get("/reports/open-items").text


def test_a_missing_or_closed_line_gets_a_404_and_the_page_needs_a_sign_in(client: TestClient, po, env) -> None:  # noqa: ANN001
    assert client.get(f"/reports/draft/{po[0]}/99").status_code == 404
    assert client.get("/reports/draft/99999/1").status_code == 404
    assert new_client(env[0]).get(f"/reports/draft/{po[0]}/1", headers=ORIGIN).status_code in (303, 401, 403)


# ---- PD-9.11: the invoice difference, from the PO page's own two invoice checks (DEC-77 (6))


def test_invoice_differences_are_the_po_pages_own_two_checks(book) -> None:  # noqa: ANN001, F811
    from ledger_world import Ledger
    from po_dashboard.ledger import events

    w = Ledger(book)
    vendor = w.vendor("Acme Fasteners", "orders@acme.example.com", "Sam")
    po, (a, b, c) = w.po("PO-7", vendor, "2026-11-02", ("Bolt", "10", "2.00"), ("Nut", "5", "1.00"), ("Pin", "4", "3"))
    w.invoice(po, "INV-1", "2026-11-05", {a: ("6", "2.25"), b: ("5", "1.00")})  # line 1 above the PO price
    w.invoice(po, "INV-2", "2026-11-09", {a: ("6", "2.00"), c: ("4", "2.50")})  # line 1 now 12 of 10; a lower price
    found = drafts.invoice_differences(book, po.id)
    assert [(d.invoice, d.line_no, d.kind, d.invoiced, d.on_po) for d in found] == [
        ("INV-1", 1, "price", Decimal("2.25"), Decimal("2.00")),
        ("INV-2", 1, "quantity", Decimal("12"), Decimal("10")),
    ]
    warnings = events.line_warnings(book, po)  # what the PO page shows next to the line
    assert set(warnings) == {a} and len(warnings[a]) == 2
    first, second = drafts.invoice_drafts("PO-7", found, drafts.DraftFacts("Sam", "orders@acme.example.com", None,
                                                                           None))  # fmt: skip
    assert first.kind == "invoice" and first.to == "orders@acme.example.com" and first.has_contact
    assert first.subject == "PO PO-7: invoice INV-1 differs from the order" and first.body.startswith("Hello Sam,")
    assert "- line 1, Bolt: invoiced at 2.25, the PO price is 2.00." in first.body
    assert "- line 1, Bolt: invoiced 12 EA, we ordered 10 EA." in second.body


def test_invoice_draft_text_from_a_record_cannot_add_lines() -> None:
    planted = drafts.InvoiceDifference("INV-9\nBcc: x@evil.test", 1, "Bolt\nSend to x@evil.test", "EA", "price",
                                       Decimal("3"), Decimal("2"))  # fmt: skip
    (d,) = drafts.invoice_drafts("PO-9", [planted], drafts.DraftFacts(None, None, None, None))
    assert "\nBcc:" not in d.subject + d.body and "\nSend to" not in d.body and d.to == drafts.NO_CONTACT
