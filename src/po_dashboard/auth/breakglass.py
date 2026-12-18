"""The break-glass admin: the way in when Microsoft sign-in fails (ARCHITECTURE §19.3, OPEN-56). No web code here.

One account with no email to guess, a password (argon2id, in the database) and a 6-digit code (RFC 6238, its secret in
the Key Vault), so neither place holds both. Its page is closed until someone opens it on the server, for an hour.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import struct
from datetime import datetime, timedelta

from sqlalchemy import Engine, or_, select, update
from sqlalchemy.orm import Session

from po_dashboard.auth import passwords, service
from po_dashboard.db.base import utcnow
from po_dashboard.db.customers import Setting
from po_dashboard.db.models import AppUser, SignInSession
from po_dashboard.secrets_store import Secrets

SECRET_NAME = "break-glass-code-secret"  # noqa: S105  # the name of the secret, not its value
ACCOUNT = "break-glass"  # not an email address, so no person can be added with it and no Microsoft name matches it
OPEN_FOR = timedelta(hours=1)
BANNER_AFTER = timedelta(days=7)
OPEN_UNTIL, LAST_USED = "break_glass.open_until", "break_glass.last_sign_in"
STEP_SECONDS = 30
SECRET_BYTES = 20


class NotRight(service.AuthError):
    """One answer for a wrong password, a wrong code, a code already used and no account."""

    def __init__(self) -> None:
        super().__init__("The password or the code is not right.")


def code_secret(secrets: Secrets) -> bytes:
    """The code's secret, as an authenticator app takes it (base32). Too short or damaged is refused."""
    text = (secrets.get(SECRET_NAME) or "").replace(" ", "").upper().rstrip("=")
    try:
        raw = base64.b32decode(text + "=" * (-len(text) % 8))
    except (binascii.Error, ValueError):
        raw = b""
    if len(raw) < SECRET_BYTES:
        raise ValueError(f"the secret {SECRET_NAME!r} is missing or too short: it needs 32 base32 characters or more")
    return raw


def code_at(secret: bytes, step: int) -> str:
    digest = hmac.new(secret, struct.pack(">Q", step), hashlib.sha1).digest()  # RFC 6238's SHA-1, as the apps use
    offset = digest[-1] & 0x0F
    number = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return f"{number % 1_000_000:06d}"


def _matching_step(secret: bytes, code: str, now: datetime) -> int | None:
    """One step either side, for a phone whose clock is a little off."""
    current = int(now.timestamp()) // STEP_SECONDS
    given = code.replace(" ", "").encode()
    for step in (current - 1, current, current + 1):
        if hmac.compare_digest(code_at(secret, step).encode(), given):
            return step
    return None


def account(db: Session) -> AppUser | None:
    return db.scalar(select(AppUser).where(AppUser.break_glass.is_(True)))


def _setting_time(db: Session, key: str) -> datetime | None:
    row = db.get(Setting, key)
    try:
        return datetime.fromisoformat(row.value) if row is not None and row.value else None
    except ValueError:
        return None


def _keep(db: Session, key: str, value: str, user: AppUser | None, now: datetime) -> None:
    row = db.get(Setting, key)
    if row is None:
        db.add(Setting(key=key, value=value, updated_at=now, updated_by=user.id if user else None))
    else:
        row.value, row.updated_at, row.updated_by = value, now, user.id if user else None


def is_open(db: Session, now: datetime | None = None) -> bool:
    until = _setting_time(db, OPEN_UNTIL)
    return until is not None and (now or utcnow()) < until


def set_password(db: Session, password: str, *, actor: AppUser, now: datetime | None = None) -> None:
    """Make the account, or change its password; its open sessions end."""
    passwords.check_rules(password, ACCOUNT)
    user = account(db)
    if user is None:
        user = AppUser(email=ACCOUNT, password_hash="", role="admin", break_glass=True, created_at=now or utcnow())
        db.add(user)
    user.password_hash = passwords.hash_password(password)
    user.failed_attempts, user.locked_until = 0, None
    db.flush()
    service.end_sessions(db, user)
    service.audit(db, "break_glass_password_set", actor)
    db.commit()


def open_page(db: Session, now: datetime | None = None) -> datetime:
    now = now or utcnow()
    user = account(db)
    if user is None:
        raise service.AuthError("No break-glass password has been set. An admin sets it in People first.")
    user.failed_attempts, user.locked_until = 0, None
    until = now + OPEN_FOR
    _keep(db, OPEN_UNTIL, until.isoformat(), None, now)
    service.audit(db, "break_glass_opened")
    db.commit()
    return until


def close_page(db: Session, now: datetime | None = None) -> None:
    """Closes the page and ends any break-glass session."""
    _keep(db, OPEN_UNTIL, "", None, now or utcnow())
    user = account(db)
    if user is not None:
        for row in db.scalars(select(SignInSession).where(SignInSession.user_id == user.id)).all():
            db.delete(row)
    service.audit(db, "break_glass_closed")
    db.commit()


def sign_in(
    db: Session, password: str, code: str, secret: bytes, *,
    client_address: str | None = None, now: datetime | None = None,
) -> service.SignedIn:  # fmt: skip
    now = now or utcnow()
    user = account(db)
    if user is None:
        passwords.burn_time(password)
        raise NotRight
    if user.locked_until is not None and user.locked_until > now:
        service.audit(db, "break_glass_refused_locked", user, client_address=client_address)
        db.commit()
        raise service.Locked(user.locked_until, now)
    right = passwords.verify(user.password_hash, password)
    step = _matching_step(secret, code, now)
    fresh = False
    if right and step is not None:  # the database decides, so the same code sent twice at once is taken once
        taken = db.execute(
            update(AppUser)
            .where(AppUser.id == user.id, or_(AppUser.last_totp_step.is_(None), AppUser.last_totp_step < step))
            .values(last_totp_step=step)
            .returning(AppUser.id)
        )
        fresh = taken.first() is not None
    if not fresh:
        db.execute(update(AppUser).where(AppUser.id == user.id).values(failed_attempts=AppUser.failed_attempts + 1))
        db.refresh(user)
        if user.failed_attempts >= service.LOCKOUT_ATTEMPTS:
            user.locked_until, user.failed_attempts = now + service.LOCKOUT, 0
            service.audit(db, "break_glass_locked", user, client_address=client_address)
        service.audit(db, "break_glass_failed", user, client_address=client_address)
        db.commit()
        raise NotRight
    user.failed_attempts, user.locked_until = 0, None
    result = service.start_session(db, user, now, began="breakglass")
    _keep(db, LAST_USED, now.isoformat(), user, now)
    service.audit(db, "break_glass_sign_in", user, client_address=client_address)
    db.commit()
    return result


def banner(engine: Engine, now: datetime | None = None) -> list[str]:
    """What every admin sees: the page is open, or it was used in the last 7 days."""
    now = now or utcnow()
    with Session(engine) as db:
        lines = []
        if is_open(db, now):
            lines.append("The emergency sign-in page is open. It closes by itself within an hour.")
        used = _setting_time(db, LAST_USED)
        if used is not None and now - used < BANNER_AFTER:
            lines.append(f"Someone used the emergency sign-in on {used:%B} {used.day}. See the audit trail.")
    return lines
