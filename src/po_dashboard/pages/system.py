"""The health page (NFR-05): the last successful scan of each mailbox, any scan error, and whether the model answers."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from po_dashboard.db.base import utcnow
from po_dashboard.models import llm
from po_dashboard.pages.common import CurrentUser, Db, render
from po_dashboard.scheduler import health

router = APIRouter()


@router.get("/system", response_class=HTMLResponse)
def system(request: Request, db: Db, user: CurrentUser) -> HTMLResponse:
    settings = request.app.state.settings
    health.forget()
    return render(request, "system.html", user, boxes=health.mailboxes(db), problems=health.problems(db),
                  model=settings.model, reachable=llm.is_reachable(settings), now=utcnow(),
                  stale_minutes=int(health.STALE_AFTER.total_seconds() // 60))  # fmt: skip
