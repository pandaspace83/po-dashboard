"""The Follow-ups screen: the alert queue with Contacted, Snooze, Dismiss and the drafted message (REQ-FU-02)."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from po_dashboard.db.alerts import Alert
from po_dashboard.ledger import followups, thresholds
from po_dashboard.ledger.errors import LedgerError
from po_dashboard.pages import tables
from po_dashboard.pages.common import CurrentUser, Db, client_address, render
from po_dashboard.rules import alerts

router = APIRouter(prefix="/follow-ups")
TABS = {"open": "To do", "quiet": "Waiting", "dismissed": "Dismissed"}


def _view(raw: str) -> str:
    return raw if raw in followups.VIEWS else "open"


def _page(request: Request, db: Db, user: CurrentUser, view: str, error: str | None = None, status: int = 200,
          page: str | None = None) -> HTMLResponse:  # fmt: skip
    today = date.today()
    rows = followups.queue(db, view, today)
    paged = tables.page_of(rows, page if page is not None else request.query_params.get("page"))
    return render(request, "follow_ups.html", user, status=status, view=view, tabs=TABS, counts=followups.counts(db),
                  rows=paged.rows, page=paged, error=error, today=today,
                  quiet_days=thresholds.load(db).contacted_quiet_business_days)  # fmt: skip


@router.get("", response_class=HTMLResponse)
def follow_ups(request: Request, db: Db, user: CurrentUser, view: str = Query("open", max_length=12)) -> HTMLResponse:
    return _page(request, db, user, _view(view))


@router.post("/{alert_id}/{action}", response_class=HTMLResponse, response_model=None)
def act(
    request: Request, db: Db, user: CurrentUser, alert_id: int, action: str,
    version: Annotated[int, Form()], view: Annotated[str, Form()] = "open", note: Annotated[str, Form()] = "",
    until: Annotated[str, Form()] = "",
) -> HTMLResponse | RedirectResponse:  # fmt: skip
    view = _view(view)
    try:
        day = date.fromisoformat(until) if until.strip() else None
    except ValueError:
        return _page(request, db, user, view, "That is not a date.", 400)
    try:
        followups.act(db, alert_id, version, action, user, date.today(), note, day, client_address(request))
        db.commit()
    except LedgerError as problem:
        db.rollback()
        known = db.get(Alert, alert_id) is not None
        return _page(request, db, user, view, str(problem), 400 if known else 404)
    alerts.refresh_quietly(db)  # a reopened alert whose condition has gone clears at once
    return RedirectResponse(f"/follow-ups?view={view}", status_code=303)
