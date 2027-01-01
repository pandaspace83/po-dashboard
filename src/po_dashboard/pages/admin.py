"""Admin: people and the follow-up thresholds. Every route needs the admin role, read from the database each time."""

from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable
from datetime import UTC
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy import text as sql

from po_dashboard.auth import breakglass, passwords, service
from po_dashboard.customers import config as settings_table
from po_dashboard.db.base import utcnow
from po_dashboard.db.models import AppUser
from po_dashboard.extraction import forwarded
from po_dashboard.ledger import thresholds
from po_dashboard.pages import mailboxes, tables
from po_dashboard.pages.common import Admin, Db, client_address, context, render, require_admin
from po_dashboard.rules import alerts

router = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])

SHOWN_FOR_SECONDS = 60
_lock = threading.Lock()
_shown: dict[int, tuple[float, tuple[str, str]]] = {}


def _keep_once(admin: AppUser, email: str, temporary: str) -> RedirectResponse:
    """Hold a temporary password in memory only (never on disk, in a cookie or in the URL) for the next page view.

    The form post answers with a redirect, so Reload repeats a harmless page view, not the action (ARCHITECTURE §10.1).
    """
    with _lock:
        _shown[admin.id] = (time.monotonic() + SHOWN_FOR_SECONDS, (email, temporary))
    return RedirectResponse("/admin/users", status_code=303)


def _take_once(admin: AppUser) -> tuple[str, str] | None:
    with _lock:
        expires, value = _shown.pop(admin.id, (0.0, ("", "")))
    return value if time.monotonic() < expires else None


def _render(request: Request, db: Db, admin: AppUser, error: str | None = None, shown: tuple[str, str] | None = None,
            status: int = 200) -> HTMLResponse:  # fmt: skip
    everyone = db.scalars(select(AppUser).where(AppUser.break_glass.is_(False)).order_by(AppUser.email)).all()
    keys: dict[str, Callable[[AppUser], Any]] = {
        "email": lambda p: p.email.lower(),
        "role": lambda p: p.role,
        "status": lambda p: 2 if p.disabled_at else 1 if p.locked_until else 0,
    }
    ordered, sorting = tables.sort_rows(everyone, request.query_params.get("sort"), keys, "email")
    page = tables.page_of(ordered, request.query_params.get("page"))
    emergency = None
    if request.app.state.settings.microsoft_sign_in:
        emergency = "set" if breakglass.account(db) else "not set"
    saved = request.query_params.get("emergency") == "saved"
    ctx = context(request, me=admin, emergency=emergency, emergency_saved=saved, people=page.rows,
                  page=page, sorting=sorting, error=error, shown=shown,
                  roles=service.ROLES)  # fmt: skip
    templates: Jinja2Templates = request.app.state.templates
    return templates.TemplateResponse(request, "users.html", ctx, status_code=status)


def _target(db: Db, user_id: int) -> AppUser | None:
    found = db.get(AppUser, user_id)
    return None if found is None or found.break_glass else found


@router.get("/users", response_class=HTMLResponse)
def users(request: Request, db: Db, admin: Admin) -> HTMLResponse:
    return _render(request, db, admin, shown=_take_once(admin))


@router.post("/users/create", response_class=HTMLResponse, response_model=None)
def create(
    request: Request, db: Db, admin: Admin, email: Annotated[str, Form()], role: Annotated[str, Form()]
) -> HTMLResponse | RedirectResponse:
    try:
        microsoft = request.app.state.settings.microsoft_sign_in
        user, temporary = service.create_user(db, email, role, actor=admin, microsoft=microsoft)
    except (service.AuthError, passwords.PasswordRejected) as problem:
        return _render(request, db, admin, error=str(problem), status=400)
    if temporary is None:
        return RedirectResponse("/admin/users", status_code=303)
    return _keep_once(admin, user.email, temporary)


@router.post("/users/{user_id}/{action}", response_class=HTMLResponse, response_model=None)
def act(
    request: Request, db: Db, admin: Admin, user_id: int, action: str,
    role: Annotated[str | None, Form()] = None,
) -> HTMLResponse | RedirectResponse:  # fmt: skip
    target = _target(db, user_id)
    offered = {"disable", "enable", "role"}
    if request.app.state.settings.microsoft_sign_in:
        offered |= {"unlink"}
    else:
        offered |= {"reset", "unlock"}
    if target is None or action not in offered:
        return _render(request, db, admin, error="That person or action was not found.", status=404)
    try:
        if action == "reset":
            return _keep_once(admin, target.email, service.reset_password(db, target, actor=admin))
        if action == "unlock":
            service.unlock(db, target, actor=admin)
        elif action == "unlink":
            service.unlink(db, target, actor=admin)
        elif action == "disable":
            service.disable(db, target, actor=admin)
        elif action == "enable":
            service.enable(db, target, actor=admin)
        elif action == "role":
            service.set_role(db, target, role or "", actor=admin)
    except service.AuthError as problem:
        return _render(request, db, admin, error=str(problem), status=400)
    return RedirectResponse("/admin/users", status_code=303)


# ---- the follow-up thresholds (DEC-75 (4), PD-5.1b)

LABELS: dict[str, tuple[str, str]] = {
    "no_ack_business_days": ("No acknowledgement", "business days after a PO is sent before it is flagged"),
    "overdue_grace_days": ("Overdue grace", "days past the promised date before a line is late"),
    "shipment_grace_days": ("Shipment late grace", "days past the latest shipment estimate before a line is late"),
    "due_soon_days": ("Due soon", "days before the promised date to nudge, if nothing has shipped"),
    "contacted_quiet_business_days": ("Contacted stays quiet", "business days an alert is quiet after Contacted"),
}


def _settings_page(
    request: Request, db: Db, admin: AppUser, values: dict[str, str] | None = None,
    errors: dict[str, str] | None = None, saved: bool = False, status: int = 200,
    domains_text: str | None = None, domains_error: str | None = None,
) -> HTMLResponse:  # fmt: skip
    current = thresholds.load(db)
    shown = values or {name: str(getattr(current, name)) for name in thresholds.NAMES}
    stored = ", ".join(sorted(settings_table.names(db, forwarded.SETTING)))
    domains = domains_text if domains_text is not None else stored
    return render(request, "settings.html", admin, status=status, labels=LABELS, values=shown, errors=errors or {},
                  defaults=thresholds.DEFAULTS, largest=thresholds.LARGEST, saved=saved, domains=domains,
                  domains_error=domains_error, domains_saved=request.query_params.get("domains") == "1",
                  gmail=mailboxes.gmail_applies(request, db), unread_only=settings_table.flag(db, "unread_only"),
                  unread_saved=request.query_params.get("unread") == "1")  # fmt: skip


@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request, db: Db, admin: Admin) -> HTMLResponse:
    return _settings_page(request, db, admin, saved=request.query_params.get("saved") == "1")


@router.post("/settings", response_class=HTMLResponse, response_model=None)
async def save_settings(request: Request, db: Db, admin: Admin) -> HTMLResponse | RedirectResponse:
    form = await request.form()
    values = {name: str(form.get(name, "")).strip() for name in thresholds.NAMES}
    errors = {name: f"Enter a whole number from 0 to {thresholds.LARGEST}." for name, raw in values.items()
              if thresholds.whole(raw) is None}  # fmt: skip
    if errors:
        return _settings_page(request, db, admin, values=values, errors=errors, status=400)
    before = thresholds.load(db)
    changed = False
    stamp = utcnow().astimezone(UTC).replace(tzinfo=None).isoformat(sep=" ")  # as the DateTime column stores it
    for name, raw in values.items():
        new, old = int(raw), getattr(before, name)
        if new == old:
            continue
        changed = True
        db.execute(
            sql("insert into setting (key, value, updated_at, updated_by) values (:k, :v, :t, :u) "
                "on conflict(key) do update set value = :v, updated_at = :t, updated_by = :u"),
            {"k": thresholds.key(name), "v": str(new), "t": stamp, "u": admin.id},
        )  # fmt: skip
        service.audit(db, "setting.update", admin, obj=thresholds.key(name), before=old, after=new,
                      client_address=client_address(request))  # fmt: skip
    db.commit()
    if changed:
        alerts.refresh_quietly(db)  # the new thresholds apply to the alerts at once
    return RedirectResponse("/admin/settings?saved=1", status_code=303)


# ---- who may forward vendor mail to the mailbox (DEC-82)

_DOMAIN = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$")


@router.post("/settings/domains", response_class=HTMLResponse, response_model=None)
async def save_company_domains(
    request: Request, db: Db, admin: Admin, domains: Annotated[str, Form()] = ""
) -> HTMLResponse | RedirectResponse:
    wanted = sorted({part.strip().lower() for part in domains.replace(";", ",").split(",") if part.strip()})
    bad = [d for d in wanted if not _DOMAIN.match(d) or d in forwarded.PUBLIC_DOMAINS]
    if bad or len(wanted) > 10:
        why = (f"{', '.join(bad)} is not a company domain (write it like example.com; a public mailbox such as "
               "outlook.com cannot be trusted)." if bad else "At most 10 domains.")  # fmt: skip
        return _settings_page(request, db, admin, domains_text=domains, domains_error=why, status=400)
    old = ", ".join(sorted(settings_table.names(db, forwarded.SETTING)))
    new = ", ".join(wanted)
    if new != old:
        stamp = utcnow().astimezone(UTC).replace(tzinfo=None).isoformat(sep=" ")
        db.execute(
            sql("insert into setting (key, value, updated_at, updated_by) values (:k, :v, :t, :u) "
                "on conflict(key) do update set value = :v, updated_at = :t, updated_by = :u"),
            {"k": forwarded.SETTING, "v": new, "t": stamp, "u": admin.id},
        )  # fmt: skip
        service.audit(db, "setting.update", admin, obj=forwarded.SETTING, before=old, after=new,
                      client_address=client_address(request))  # fmt: skip
        db.commit()
    return RedirectResponse("/admin/settings?domains=1", status_code=303)


# ---- read only unread mail (DEC-83)


@router.post("/settings/unread", response_class=HTMLResponse, response_model=None)
async def save_unread_only(
    request: Request, db: Db, admin: Admin, unread_only: Annotated[str, Form()] = ""
) -> RedirectResponse:
    old, new = settings_table.text(db, "unread_only"), "1" if unread_only == "1" else "0"
    if new != old:
        stamp = utcnow().astimezone(UTC).replace(tzinfo=None).isoformat(sep=" ")
        db.execute(
            sql("insert into setting (key, value, updated_at, updated_by) values (:k, :v, :t, :u) "
                "on conflict(key) do update set value = :v, updated_at = :t, updated_by = :u"),
            {"k": "unread_only", "v": new, "t": stamp, "u": admin.id},
        )  # fmt: skip
        service.audit(db, "setting.update", admin, obj="unread_only", before=old, after=new,
                      client_address=client_address(request))  # fmt: skip
        db.commit()
    return RedirectResponse("/admin/settings?unread=1", status_code=303)
