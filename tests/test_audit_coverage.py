"""Every route that changes something is on this list, with the audit action it writes (NFR-03, 2026-12-05).

The per-section tests (`test_customer_security.py`, `test_audit_screen.py`) check that actions leave their rows. This
one keeps the list whole: a new changing route anywhere in the app fails here until someone decides what it audits, or
says why it changes nothing; and every action named here must really be written by the code, so the list cannot point
at nothing."""

from __future__ import annotations

import ast
from pathlib import Path

from sqlalchemy import Engine

from po_dashboard.config import Settings
from po_dashboard.db.migrate import upgrade
from po_dashboard.web import create_app

NOTHING = "changes nothing"  # a preview or a form check: it keeps nothing until a person confirms

ROUTES: dict[tuple[str, str], tuple[str, ...]] = {
    ("POST", "/sign-in"): ("sign_in", "sign_in_failed", "sign_in_refused_locked"),
    ("POST", "/sign-out"): ("sign_out",),
    ("POST", "/change-password"): ("password_changed", "password_change_refused"),
    ("POST", "/admin/users/create"): ("user_created",),
    ("POST", "/admin/users/{user_id}/{action}"): (
        "user_disabled", "user_enabled", "password_reset", "account_unlocked", "role_changed",
        "microsoft_account_unlinked",
    ),
    ("POST", "/admin/settings"): ("setting.update",),
    ("POST", "/admin/settings/domains"): ("setting.update",),
    ("POST", "/admin/settings/unread"): ("setting.update",),
    ("POST", "/assistant"): ("assistant.ask",),
    ("POST", "/customer-orders/create"): ("customer_po.create",),
    ("POST", "/customer-orders/import"): (NOTHING,),
    ("POST", "/customer-orders/import/confirm"): ("customer_po.import",),
    ("POST", "/customer-orders/waiting/{waiting_id}/resolve"): ("customer_po.waiting_resolve",),
    ("POST", "/customer-orders/waiting/{waiting_id}/reject"): ("customer_po.waiting_reject",),
    ("POST", "/customer-orders/{order_id}/approve"): ("customer_po.approve",),
    ("POST", "/customer-orders/{order_id}/reject"): ("customer_po.reject",),
    ("POST", "/customer-orders/{order_id}/state"): ("customer_po.state",),
    ("POST", "/customer-orders/{order_id}/link"): ("reconciliation.link",),
    ("POST", "/customer-orders/{order_id}/reject-invoice"): ("reconciliation.reject",),
    ("POST", "/customer-orders/{order_id}/withdraw"): ("reconciliation.withdraw",),
    ("POST", "/customers/create"): ("customer.create",),
    ("POST", "/customers/{customer_id}/update"): ("customer.update",),
    ("POST", "/customers/{customer_id}/active"): ("customer.activate", "customer.deactivate"),
    ("POST", "/customers/{customer_id}/names/add"): ("customer.name_add",),
    ("POST", "/customers/{customer_id}/names/{name_id}/remove"): ("customer.name_remove",),
    ("POST", "/customers/{customer_id}/domains/add"): ("customer.domain_add",),
    ("POST", "/customers/{customer_id}/domains/{domain_id}/remove"): ("customer.domain_remove",),
    ("POST", "/documents/failed/{extraction_id}/retry"): ("extraction.retry",),
    ("POST", "/documents/failed/{extraction_id}/dismiss"): ("extraction.dismiss",),
    ("POST", "/review/{extraction_id}/vendor"): ("extraction.vendor",),
    ("POST", "/review/accept-clean"): ("extraction.accept_clean", "extraction.accept"),
    ("POST", "/orders/{po_id}/ack"): ("ack.record",),
    ("POST", "/orders/{po_id}/shipments"): ("shipment.record",),
    ("POST", "/orders/{po_id}/invoices"): ("invoice.record",),
    ("POST", "/orders/{po_id}/entries/{kind}/{entry_id}/remove"): ("{kind}.remove",),
    ("POST", "/orders/{po_id}/close"): ("line.close",),
    ("POST", "/orders/{po_id}/lines/{line_id}/reopen"): ("line.reopen",),
    ("POST", "/follow-ups/{alert_id}/{action}"): ("alert.{action}",),
    ("POST", "/mailboxes/connect"): ("mailbox.connect",),
    ("POST", "/mailboxes/{mailbox_id}/disconnect"): ("mailbox.disconnect",),
    ("POST", "/orders/create"): ("po.create",),
    ("POST", "/orders/import"): ("po.import",),
    ("POST", "/orders/quickbooks"): (NOTHING,),
    ("POST", "/orders/quickbooks/create"): ("quickbooks.load",),
    ("POST", "/review/{extraction_id}/accept"): ("extraction.accept",),
    ("POST", "/review/{extraction_id}/reject"): ("extraction.reject",),
    ("POST", "/review/{extraction_id}/file"): ("extraction.file",),
    ("POST", "/review/{extraction_id}/attach"): ("extraction.attach",),
    ("POST", "/sales-invoices/upload"): (NOTHING,),
    ("POST", "/sales-invoices/preview"): (NOTHING,),
    ("POST", "/sales-invoices/confirm"): ("sales_import.apply",),
    ("POST", "/sales-invoices/names/map"): ("sales_invoice.map_customer",),
    ("POST", "/sales-invoices/{invoice_id}/resolve"): ("sales_invoice.{action}",),
    ("POST", "/sales-invoices/{invoice_id}/place"): ("reconciliation.link",),
    ("POST", "/vendors/create"): ("vendor.create",),
    ("POST", "/vendors/import"): ("vendor.import",),
    ("POST", "/vendors/{vendor_id}/update"): ("vendor.update",),
    ("POST", "/vendors/{vendor_id}/domains/add"): ("vendor.domain_add",),
    ("POST", "/vendors/{vendor_id}/domains/{domain_id}/remove"): ("vendor.domain_remove",),
    ("POST", "/vendors/{vendor_id}/parts/{part_id}/approve"): ("vendor.part_approve",),
    ("POST", "/vendors/{vendor_id}/parts/{part_id}/decline"): ("vendor.part_decline",),
    ("POST", "/vendors/{vendor_id}/parts/{part_id}/remove"): ("vendor.part_remove",),
}  # fmt: skip


def _written_actions() -> set[str]:
    """Every action name the code passes to `audit(...)`, as written (an f-string keeps its {placeholders})."""
    found: set[str] = set()

    def names(node: ast.expr) -> list[str]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return [node.value]
        if isinstance(node, ast.IfExp):
            return names(node.body) + names(node.orelse)
        if isinstance(node, ast.JoinedStr):
            return [
                "".join(
                    v.value if isinstance(v, ast.Constant) else "{" + ast.unparse(v.value) + "}" for v in node.values
                )
            ]
        return []

    for path in (Path(__file__).parent.parent / "src").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call) and len(node.args) >= 2:
                fn = node.func
                if (fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", None)) == "audit":
                    found.update(names(node.args[1]))
    return found


def _changing_routes(tmp_path: Path) -> set[tuple[str, str]]:
    settings = Settings(data_dir=tmp_path)
    engine: Engine = upgrade(settings)
    try:
        app = create_app(settings, engine, start_scanner=False)
        return {
            (method.upper(), template)
            for template, methods in app.openapi()["paths"].items()
            for method in methods
            if method != "get"
        }
    finally:
        engine.dispose()


def test_every_changing_route_in_the_app_is_listed_with_what_it_audits(tmp_path: Path) -> None:
    actual = _changing_routes(tmp_path)
    assert actual - set(ROUTES) == set(), "a route that changes something is not on the audit list"
    assert set(ROUTES) - actual == set(), "the audit list names a route that no longer exists"


def test_every_action_on_the_list_is_really_written_by_the_code() -> None:
    written = _written_actions()
    wanted = {a for actions in ROUTES.values() for a in actions if a != NOTHING}
    assert wanted - written == set(), "the list names an audit action the code never writes"
