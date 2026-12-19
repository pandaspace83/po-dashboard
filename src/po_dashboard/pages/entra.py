"""Sign-in routes of the `production` profile only (ARCHITECTURE §19.3): Microsoft, and the break-glass page.

Microsoft's page sends the browser back from another site, so the `SameSite=Strict` session cookie would not go with a
redirect from here: the callback answers with a page that moves on by itself.
"""

from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates

from po_dashboard.auth import breakglass, passwords, service
from po_dashboard.auth.entra import EntraRefused
from po_dashboard.auth.gate import SIGN_IN_COOKIE, cookie_value
from po_dashboard.auth.microsoft import CALLBACK_PATH, FLOW_SECONDS
from po_dashboard.db.models import SignInSession
from po_dashboard.pages import admin
from po_dashboard.pages.common import Admin, Db, client_address, context, set_session_cookie

router = APIRouter()
FLOW_COOKIE = "__Host-po_entra"
_STATUS = {"busy": 503, "unreachable": 503, "keys_unavailable": 503}


def _refused(request: Request, problem: EntraRefused) -> HTMLResponse:
    templates: Jinja2Templates = request.app.state.templates
    response = templates.TemplateResponse(
        request, "sign_in.html", context(request, error=str(problem)), status_code=_STATUS.get(problem.code, 403)
    )
    response.delete_cookie(FLOW_COOKIE, path="/", secure=True)
    return response


@router.get("/sign-in/microsoft", response_model=None)
def start(request: Request) -> Response:
    try:
        url, cookie = request.app.state.microsoft.begin()
    except EntraRefused as problem:
        return _refused(request, problem)
    response = RedirectResponse(url, status_code=303)
    # Lax, not Strict: it has to come back with Microsoft's redirect.
    response.set_cookie(
        FLOW_COOKIE, cookie, max_age=FLOW_SECONDS, httponly=True, secure=True, samesite="lax", path="/"
    )
    return response


@router.get(CALLBACK_PATH, response_model=None)
def callback(request: Request, db: Db, state: str = "", code: str = "", error: str = "") -> HTMLResponse:
    headers = {k.lower(): v for k, v in request.scope["headers"]}
    try:
        person = request.app.state.microsoft.finish(
            cookie_value(headers, FLOW_COOKIE), state[:200], code[:4000], error[:200], client_address(request)
        )
        result = service.microsoft_sign_in(db, person, client_address=client_address(request))
    except EntraRefused as problem:
        if problem.genuine:  # only what Microsoft really signed is recorded
            service.audit(db, f"sign_in_refused_{problem.code}", client_address=client_address(request))
            db.commit()
        return _refused(request, problem)
    templates: Jinja2Templates = request.app.state.templates
    response = templates.TemplateResponse(request, "entra_returned.html", context(request))
    set_session_cookie(response, request.app.state.settings, result.token)
    response.delete_cookie(FLOW_COOKIE, path="/", secure=True)
    return response


def _emergency(request: Request, token: str, status: int = 200, error: str | None = None) -> HTMLResponse:
    templates: Jinja2Templates = request.app.state.templates
    return templates.TemplateResponse(
        request, "break_glass.html", context(request, form_token=token, error=error), status_code=status
    )


def _only_while_open(db: Db) -> None:
    if not breakglass.is_open(db):
        raise HTTPException(404)


@router.get("/sign-in/emergency", response_model=None)
def emergency_page(request: Request, db: Db) -> Response:
    _only_while_open(db)
    if request.scope.get("state", {}).get("user_id"):
        return RedirectResponse("/", status_code=303)
    headers = {k.lower(): v for k, v in request.scope["headers"]}
    token = cookie_value(headers, SIGN_IN_COOKIE) or secrets.token_urlsafe(32)
    response = _emergency(request, token)
    response.set_cookie(SIGN_IN_COOKIE, token, httponly=True, samesite="strict", secure=True, path="/")
    return response


@router.post("/sign-in/emergency", response_model=None)
def emergency_sign_in(
    request: Request, db: Db, password: Annotated[str, Form()], code: Annotated[str, Form()]
) -> Response:
    _only_while_open(db)
    settings = request.app.state.settings
    try:
        secret = breakglass.code_secret(request.app.state.secrets)
        result = breakglass.sign_in(
            db, password[:200], code[:20], secret, client_address=client_address(request)
        )
    except (service.AuthError, ValueError) as problem:
        headers = {k.lower(): v for k, v in request.scope["headers"]}
        return _emergency(request, cookie_value(headers, SIGN_IN_COOKIE) or "", 401, str(problem))
    response = RedirectResponse("/", status_code=303)
    set_session_cookie(response, settings, result.token)
    response.delete_cookie(SIGN_IN_COOKIE)
    return response


@router.post("/admin/break-glass/password", response_model=None)
def set_emergency_password(
    request: Request, db: Db, me: Admin, new: Annotated[str, Form()], again: Annotated[str, Form()]
) -> Response:
    session = db.get(SignInSession, request.scope.get("state", {}).get("session_id"))
    problem = None
    if session is None or session.began != "microsoft":
        problem = "Only an admin signed in with Microsoft sets the emergency password."
    elif new != again:
        problem = "The two passwords did not match."
    else:
        try:
            breakglass.set_password(db, new, actor=me)
        except passwords.PasswordRejected as refused:
            problem = str(refused)
    if problem:
        return admin._render(request, db, me, error=problem, status=400)
    return RedirectResponse("/admin/users?emergency=saved", status_code=303)
