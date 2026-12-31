"""The web app: the gate in front, then pages (ARCHITECTURE §9, §10.1)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import Engine, text
from starlette.exceptions import HTTPException

from po_dashboard import __version__
from po_dashboard.auth import breakglass, microsoft
from po_dashboard.auth.gate import Gate
from po_dashboard.config import ConfigError, Settings
from po_dashboard.db.migrate import upgrade
from po_dashboard.display import day, moment
from po_dashboard.extraction import review as review_rules
from po_dashboard.extraction.again import Rematcher
from po_dashboard.extraction.runner import Extractor
from po_dashboard.intake.store import FileStore
from po_dashboard.models import llm
from po_dashboard.ops import offsite
from po_dashboard.pages import (
    account,
    admin,
    assistant,
    audit,
    customer_orders,
    customers,
    documents,
    entra,
    entries,
    errors,
    followups,
    mailboxes,
    orders,
    quickbooks,
    reports,
    review,
    sales_invoices,
    system,
    vendors,
)
from po_dashboard.pages.formats import money, quantity
from po_dashboard.pages.tables import with_query
from po_dashboard.scheduler.health import banner as health_banner
from po_dashboard.scheduler.loop import run_backups, run_extractor, run_forever, run_rematch, run_rules
from po_dashboard.scheduler.reminder import reminder as report_reminder
from po_dashboard.scheduler.scanner import Scanner
from po_dashboard.secrets_store import open_secrets

HERE = Path(__file__).parent
APP_NAME = "RaceSpec Internal Dashboard"


def create_app(
    settings: Settings | None = None, engine: Engine | None = None, *, start_scanner: bool = False
) -> FastAPI:
    """`start_scanner` is true only for `po-dashboard serve`: tests and tools build the app without a clock."""
    settings = settings or Settings.from_env()
    engine = engine or upgrade(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        tasks: list[asyncio.Task[None]] = []
        if start_scanner:  # the clocks: mail comes in, the model reads (DEC-54), and the alert rules run hourly
            store = FileStore(settings.data_dir / "originals")
            scanner = Scanner(engine, store, model=settings.model, settings=settings)
            tasks.append(asyncio.create_task(run_forever(scanner)))
            reader = Extractor(engine, store, settings, extract=llm.extract, read_party=llm.read_party)
            tasks.append(asyncio.create_task(run_extractor(reader)))
            tasks.append(asyncio.create_task(run_rematch(Rematcher(engine, store))))
            tasks.append(asyncio.create_task(run_rules(engine)))
            tasks.append(asyncio.create_task(run_backups(settings)))
        try:
            yield
        finally:
            for task in tasks:
                task.cancel()
            backend = getattr(_app.state, "assistant_backend", None)
            if backend is not None:
                backend.close()  # the assistant's read-only engine (PD-9.12)

    app = FastAPI(
        title="PO Dashboard", version=__version__, docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.secrets = open_secrets(settings)  # Keychain, or files outside local; tests put an in-memory one here
    app.state.google_http = None  # the HTTP client for Google's calls; tests put a pretend Google here
    app.state.templates = Jinja2Templates(directory=HERE / "templates")
    app.state.templates.env.globals.update(
        app_name=APP_NAME,
        has_logo=(HERE / "static" / "brand" / "logo.png").is_file(),
        with_query=with_query,
        microsoft_sign_in=settings.microsoft_sign_in,
        break_glass_banner=lambda: breakglass.banner(engine) if settings.microsoft_sign_in else [],
        report_reminder=lambda: report_reminder(engine),
        health_banner=lambda: [*health_banner(engine), *offsite.problems(settings, datetime.now().astimezone())],
    )

    app.state.templates.env.filters.update(
        quantity=quantity, money=money, day=day, moment=moment, flag_count=review_rules.flag_count,
        tracking_links=review_rules.tracking_links
    )

    @app.get("/health")
    def health() -> JSONResponse:
        """Up or down only (down if the database cannot be read). Model and scan details need a sign-in."""
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:
            return JSONResponse({"status": "down"}, status_code=503)
        return JSONResponse({"status": "ok"})

    app.include_router(account.router)
    if settings.entra_tenant_id and settings.entra_client_id and settings.microsoft_sign_in:
        app.state.microsoft = microsoft.Microsoft(
            app.state.secrets, settings.entra_tenant_id, settings.entra_client_id,
            f"https://{settings.public_names[0]}{microsoft.CALLBACK_PATH}",
        )  # fmt: skip
        if not app.state.microsoft.has_certificate():
            raise ConfigError("the Microsoft sign-in's certificate is not in the secrets folder (ARCHITECTURE 19.4)")
        try:
            breakglass.code_secret(app.state.secrets)
        except ValueError as problem:
            raise ConfigError(str(problem)) from None
        app.include_router(entra.router)
    app.include_router(admin.router)
    app.include_router(documents.router)
    app.include_router(review.router)
    app.include_router(customers.router)
    app.include_router(customer_orders.router)
    app.include_router(sales_invoices.router)
    app.include_router(mailboxes.router)
    app.include_router(mailboxes.public)
    app.include_router(audit.router)
    app.include_router(vendors.router)
    app.include_router(quickbooks.router)  # before orders: /orders/quickbooks is not /orders/{id}
    app.include_router(orders.router)
    app.include_router(entries.router)
    app.include_router(reports.router)
    app.include_router(followups.router)
    app.include_router(assistant.router)
    app.include_router(system.router)
    app.add_exception_handler(HTTPException, errors.http_error)
    app.add_exception_handler(RequestValidationError, errors.validation_error)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    app.add_middleware(Gate, settings=settings, engine=engine)
    return app
