"""The two Microsoft sign-in routes (ARCHITECTURE §19.3). Only the `production` profile has them.

Microsoft's page sends the browser back from another site, so the `SameSite=Strict` session cookie would not go with a
redirect from here: the callback answers with a page that moves on by itself.
"""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates

from po_dashboard.auth import service
from po_dashboard.auth.entra import EntraRefused
from po_dashboard.auth.gate import cookie_value
from po_dashboard.auth.microsoft import CALLBACK_PATH, FLOW_SECONDS
from po_dashboard.pages.common import Db, client_address, context, set_session_cookie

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
            cookie_value(headers, FLOW_COOKIE), state[:200], code[:4000], error[:200]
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
