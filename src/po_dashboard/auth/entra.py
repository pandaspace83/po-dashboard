"""The app's own check of a Microsoft Entra ID token (ARCHITECTURE §19.3, DEC-109). No web code here.

MSAL hands back the token's claims without checking any of them, so nothing it decodes is trusted: this module takes the
raw token and accepts it only when every rule below holds. A missing claim is a refusal, never a pass. No error and no
log line holds any part of a token.
"""

from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import dataclass
from typing import Any

import jwt

AUTHORITY = "https://login.microsoftonline.com"
ALGORITHM = "RS256"  # what Entra signs with; no other is accepted, whatever the token's header says
LEEWAY_SECONDS = 120
KEYS_LIFETIME_SECONDS = 3600  # an unknown key id fetches them again, at most every 30 seconds (PyJWT)
KEYS_TIMEOUT_SECONDS = 10
_GUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")

# Why a token was refused, in words that are safe to show and to audit.
REASONS = {
    "keys_unavailable": "Microsoft's signing keys could not be read. Try again in a minute.",
    "token_invalid": "Microsoft's sign-in answer could not be verified. Sign in again.",
    "no_mfa": "This app needs multi-factor authentication, and this sign-in had none. Ask your administrator.",
    "guest": "Guest accounts cannot use this app.",
    "claim_missing": "Microsoft's sign-in answer is missing something this app needs. Ask your administrator.",
    "expired": "That sign-in took too long or started somewhere else. Sign in again.",
    "not_completed": "Microsoft did not complete the sign-in. Try again, or ask your administrator.",
    "unreachable": "Microsoft could not be reached. Try again in a minute.",
    "busy": "Too many sign-ins at once. Try again in a moment.",
    "not_in_people": "You are not in this app's list of people. Ask an admin of this app to add you.",
    "disabled": "Your account in this app is switched off. Ask an admin of this app.",
}


class EntraRefused(Exception):
    """`genuine` is true when Microsoft really signed the token for this app: only those refusals are audited, so a
    stranger cannot fill the audit trail with made-up tokens."""

    def __init__(self, code: str, *, genuine: bool = False) -> None:
        super().__init__(REASONS[code])
        self.code = code
        self.genuine = genuine


@dataclass(frozen=True)
class Person:
    oid: str  # the person, for good: the only thing later sign-ins are matched on
    username: str | None  # used once, to link someone an admin added; never to authorise after that


def guid(value: str) -> str:
    """A tenant or app id as a real id, lower case. `common`, `organizations` and domain names are refused."""
    cleaned = value.strip().lower()
    if not _GUID.fullmatch(cleaned):
        raise ValueError("a Microsoft tenant id and app id must be the 36-character ids, not a name")
    return cleaned


class TokenCheck:
    def __init__(self, tenant_id: str, client_id: str, keys: jwt.PyJWKClient | None = None) -> None:
        self.tenant_id, self.client_id = guid(tenant_id), guid(client_id)
        self.issuer = f"{AUTHORITY}/{self.tenant_id}/v2.0"
        self.keys_url = f"{AUTHORITY}/{self.tenant_id}/discovery/v2.0/keys"
        self._keys = keys or jwt.PyJWKClient(
            self.keys_url, lifespan=KEYS_LIFETIME_SECONDS, timeout=KEYS_TIMEOUT_SECONDS
        )

    def check(self, token: object, *, nonce: str) -> Person:
        """`nonce` is the one in MSAL's sign-in flow. MSAL sends Microsoft its SHA-256, so that is what comes back."""
        claims = self._verified(token)
        sent = hashlib.sha256(nonce.encode()).hexdigest()
        got = claims.get("nonce")
        if not nonce or not isinstance(got, str) or not hmac.compare_digest(got.encode(), sent.encode()):
            raise EntraRefused("token_invalid", genuine=True)
        if claims.get("tid") != self.tenant_id:
            raise EntraRefused("token_invalid", genuine=True)
        amr = claims.get("amr")
        if not isinstance(amr, list) or "mfa" not in amr:
            raise EntraRefused("no_mfa", genuine=True)
        acct = claims.get("acct")
        if type(acct) is not int:  # `False == 0` in Python, so the type is checked as well
            raise EntraRefused("claim_missing", genuine=True)
        if acct != 0:
            raise EntraRefused("guest", genuine=True)
        oid = claims.get("oid")
        if not isinstance(oid, str) or not _GUID.fullmatch(oid.lower()):
            raise EntraRefused("claim_missing", genuine=True)
        username = claims.get("preferred_username")
        return Person(oid.lower(), username if isinstance(username, str) and username else None)

    def _verified(self, token: object) -> dict[str, Any]:
        """The claims, once the signature, issuer, audience and times hold."""
        if not isinstance(token, str) or not token:
            raise EntraRefused("token_invalid")
        try:
            key = self._keys.get_signing_key_from_jwt(token)
            return jwt.decode(
                token,
                key.key,
                algorithms=[ALGORITHM],
                audience=self.client_id,
                issuer=self.issuer,
                leeway=LEEWAY_SECONDS,
                options={"require": ["exp", "nbf", "iat", "iss", "aud"], "strict_aud": True},
            )
        except jwt.PyJWKClientConnectionError:
            raise EntraRefused("keys_unavailable") from None
        except (jwt.PyJWTError, ValueError, TypeError, KeyError):
            raise EntraRefused("token_invalid") from None
