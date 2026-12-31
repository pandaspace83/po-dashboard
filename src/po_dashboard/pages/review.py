"""The Review screens (PD-4.4, ARCHITECTURE section 6.4, DEC-54): the documents the model read, waiting for a person.
Anyone signed in may use them (DEC-29); every action is audited. The original is served as a download only."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy import func, select

from po_dashboard.db.ledger import Vendor
from po_dashboard.db.mail import Extraction, SourceDocument, SourceMessage
from po_dashboard.db.models import AppUser
from po_dashboard.extraction import accept as accepting
from po_dashboard.extraction import again, review
from po_dashboard.intake.store import FileStore
from po_dashboard.ledger import vendor_parts
from po_dashboard.ledger.errors import LedgerError, parse_seen
from po_dashboard.pages import tables
from po_dashboard.pages.common import CurrentUser, Db, render
from po_dashboard.rules import alerts

router = APIRouter(prefix="/review")


def _store(request: Request) -> FileStore:
    return FileStore(request.app.state.settings.data_dir / "originals")


@router.get("", response_class=HTMLResponse)
def index(request: Request, db: Db, user: CurrentUser) -> HTMLResponse:
    show = request.query_params.get("show", "waiting")
    show = show if show in review.SHOWS else "waiting"
    page = tables.page_of(review.listing(db, show), request.query_params.get("page"))
    return render(
        request,
        "review.html",
        user,
        page=page,
        show=show,
        titles=review.TITLES,
        counts=review.counts(db),
        clean=[row for row, _, _ in page.rows if again.looks_clean(row)] if show == "waiting" else [],
        parts=vendor_parts.waiting(db)[:20],
        pressed={k: _count(request.query_params.get(k)) for k in ("accepted", "left")},
    )


def _count(raw: str | None) -> int:
    """A small number from the address, for the line that says what happened; anything else is 0."""
    return int(raw) if raw and raw.isascii() and raw.isdigit() and len(raw) < 5 else 0


@router.post("/accept-clean", response_class=HTMLResponse, response_model=None)
async def accept_clean(request: Request, db: Db, user: CurrentUser) -> Response:
    """Accept every document the page showed with nothing to check (DEC-115 (5)); each is checked again first."""
    shown: list[tuple[int, int]] = []
    for value in (await request.form()).getlist("doc")[: tables.PAGE_SIZE]:
        ident, _, version = value.partition(":") if isinstance(value, str) else ("", "", "")
        if ident.isascii() and ident.isdigit() and version.isascii() and version.isdigit():
            shown.append((int(ident), int(version)))
    client = request.client.host if request.client else None
    done = again.accept_clean(db, _store(request), shown, user, client)
    if done.accepted:
        alerts.refresh_quietly(db)
    return RedirectResponse(f"/review?accepted={done.accepted}&left={done.left}", status_code=303)


def _message_page(
    request: Request, db: Db, user: AppUser, message_id: int, error: str | None = None, status: int = 200
) -> HTMLResponse:
    found = review.message_view(db, _store(request), message_id)
    if found is None:
        raise HTTPException(404)
    message, documents = found
    vendors = db.scalars(select(Vendor).order_by(func.lower(Vendor.name))).all() if any(
        d.can_choose_vendor for d in documents) else []  # fmt: skip
    return render(request, "review_message.html", user, status, message=message, documents=documents, error=error,
                  vendors=vendors,
                  parts=vendor_parts.waiting(db, document_ids=[d.document.id for d in documents]))  # fmt: skip


@router.get("/message/{message_id}", response_class=HTMLResponse)
def message_page(request: Request, db: Db, user: CurrentUser, message_id: int) -> HTMLResponse:
    return _message_page(request, db, user, message_id)


def _then(
    db: Db,
    request: Request,
    user: AppUser,
    extraction_id: int,
    act: Callable[[], object],
    where: Callable[[int], str],
    changes_ledger: bool = False,
) -> Response:
    """Run one action; on a refusal show the message's page again with the reason, otherwise go on to `where`. An
    action that changed the ledger brings the alerts up to date afterwards (DEC-75 (1))."""
    row = db.get(Extraction, extraction_id)
    document = db.get(SourceDocument, row.document_id) if row else None
    if document is None:
        raise HTTPException(404)
    try:
        act()
        db.commit()
    except LedgerError as problem:
        db.rollback()
        return _message_page(request, db, user, document.message_id, str(problem), 400)
    message_id = document.message_id
    if changes_ledger:
        alerts.refresh_quietly(db)
    return RedirectResponse(where(message_id), status_code=303)


@router.post("/{extraction_id}/accept", response_class=HTMLResponse, response_model=None)
async def accept(request: Request, db: Db, user: CurrentUser, extraction_id: int) -> Response:
    """Accept with the values in the form (DEC-08). The form's field names are in the Review page; the token and the
    extraction's version come with it, so a second Accept of the same document is refused."""
    form = {key: value for key, value in (await request.form()).items() if isinstance(value, str)}
    client = request.client.host if request.client else None

    def act() -> None:
        accepting.accept(db, extraction_id, parse_seen(form.get("version")), form, user, client)

    return _then(db, request, user, extraction_id, act, lambda message_id: f"/review/message/{message_id}",
                 changes_ledger=True)  # fmt: skip


@router.post("/{extraction_id}/reject", response_class=HTMLResponse, response_model=None)
def reject(
    request: Request, db: Db, user: CurrentUser, extraction_id: int,
    version: Annotated[str, Form()] = "", reason: Annotated[str, Form()] = "",
) -> Response:  # fmt: skip
    def act() -> None:
        review.reject(db, extraction_id, parse_seen(version), reason, user)

    return _then(db, request, user, extraction_id, act, lambda _message: "/review")


@router.post("/{extraction_id}/file", response_class=HTMLResponse, response_model=None)
def file_it(
    request: Request, db: Db, user: CurrentUser, extraction_id: int, version: Annotated[str, Form()] = ""
) -> Response:
    def act() -> None:
        review.file_as_no_facts(db, extraction_id, parse_seen(version), user)

    return _then(db, request, user, extraction_id, act, lambda _message: "/review?show=no_facts")


@router.post("/{extraction_id}/attach", response_class=HTMLResponse, response_model=None)
def attach(
    request: Request, db: Db, user: CurrentUser, extraction_id: int, version: Annotated[str, Form()] = "",
    po_id: Annotated[str, Form()] = "", po_number: Annotated[str, Form()] = "",
) -> Response:  # fmt: skip
    def act() -> None:
        found = review.find_po(db, po_id, po_number)
        review.attach(db, _store(request), extraction_id, parse_seen(version), found, user)

    return _then(db, request, user, extraction_id, act, lambda message_id: f"/review/message/{message_id}")


@router.post("/{extraction_id}/vendor", response_class=HTMLResponse, response_model=None)
def choose_vendor(
    request: Request, db: Db, user: CurrentUser, extraction_id: int, version: Annotated[str, Form()] = "",
    vendor_id: Annotated[str, Form()] = "",
) -> Response:  # fmt: skip
    def act() -> None:
        review.choose_vendor(db, _store(request), extraction_id, parse_seen(version), vendor_id, user)

    return _then(db, request, user, extraction_id, act, lambda message_id: f"/review/message/{message_id}")


@router.get("/original/{document_id}")
def original(request: Request, db: Db, user: CurrentUser, document_id: int) -> Response:
    document = db.get(SourceDocument, document_id)
    message = db.get(SourceMessage, document.message_id) if document else None
    if document is None or message is None:
        raise HTTPException(404)
    view = request.query_params.get("view") == "1"
    try:
        data, media_type, name, inline = review.original(document, message, _store(request), view)
    except (OSError, ValueError) as problem:
        raise HTTPException(404) from problem
    headers = {
        "Content-Disposition": f'{"inline" if inline else "attachment"}; filename="{name}"',
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store",
    }
    if inline:
        headers["Content-Security-Policy"] = "sandbox"
    return Response(data, media_type=media_type, headers=headers)
