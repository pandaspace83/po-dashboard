"""The check of a Microsoft Entra ID token (ARCHITECTURE §19.3, DEC-109; TC-SEC-10). Made-up ids and keys only."""

from __future__ import annotations

import base64
import hashlib
import json
import time
from typing import Any
from urllib.parse import parse_qs, urlsplit

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from msal.oauth2cli.oidc import Client as MsalOidcClient  # type: ignore[import-untyped]

from po_dashboard.auth.entra import EntraRefused, Person, TokenCheck

TENANT = "11111111-2222-3333-4444-555555555555"
APP = "66666666-7777-8888-9999-aaaaaaaaaaaa"
OID = "bbbbbbbb-cccc-dddd-eeee-ffffffffffff"
NONCE = "a-made-up-nonce"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def jwks(kid: str = "key-1", key: rsa.RSAPrivateKey = KEY) -> dict[str, Any]:
    public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
    return {"keys": [{**public, "kid": kid, "use": "sig", "alg": "RS256"}]}


class Keys(jwt.PyJWKClient):
    """Microsoft's key address, answered from memory: PyJWT's own choosing of the key still runs."""

    def __init__(self, url: str, answer: dict[str, Any] | Exception) -> None:
        super().__init__(url)
        self.answer, self.fetches = answer, 0

    def fetch_data(self) -> Any:
        self.fetches += 1
        if isinstance(self.answer, Exception):
            raise self.answer
        assert self.jwk_set_cache is not None
        self.jwk_set_cache.put(self.answer)
        self._last_successful_fetch = time.monotonic()  # as the real one does: the 30-second pause hangs on it
        return self.answer


def checker(answer: dict[str, Any] | Exception | None = None) -> TokenCheck:
    url = f"https://login.microsoftonline.com/{TENANT}/discovery/v2.0/keys"
    return TokenCheck(TENANT, APP, keys=Keys(url, answer if answer is not None else jwks()))


def claims(**changes: Any) -> dict[str, Any]:
    now = int(time.time())
    base = {
        "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0", "tid": TENANT, "aud": APP, "oid": OID,
        "iat": now, "nbf": now, "exp": now + 3600, "nonce": hashlib.sha256(NONCE.encode()).hexdigest(),
        "amr": ["pwd", "mfa"], "acct": 0, "preferred_username": "buyer@example.com",
    }  # fmt: skip
    return {k: v for k, v in {**base, **changes}.items() if v is not ...}


def token(key: rsa.RSAPrivateKey = KEY, kid: str = "key-1", **changes: Any) -> str:
    return jwt.encode(claims(**changes), key, algorithm="RS256", headers={"kid": kid})


def refused(raw: object, check: TokenCheck | None = None, nonce: str = NONCE) -> EntraRefused:
    with pytest.raises(EntraRefused) as caught:
        (check or checker()).check(raw, nonce=nonce)
    return caught.value


def test_a_good_token_gives_the_person() -> None:
    assert checker().check(token(), nonce=NONCE) == Person(OID, "buyer@example.com")
    assert checker().check(token(preferred_username=...), nonce=NONCE) == Person(OID, None)


def test_the_keys_come_from_the_one_tenant_over_https() -> None:
    check = TokenCheck(TENANT.upper(), APP)
    assert check.keys_url == f"https://login.microsoftonline.com/{TENANT}/discovery/v2.0/keys"
    assert check.issuer == f"https://login.microsoftonline.com/{TENANT}/v2.0"


@pytest.mark.parametrize("name", ["common", "organizations", "consumers", "example.onmicrosoft.com", "", "1234"])
def test_a_tenant_or_app_that_is_not_an_id_is_refused(name: str) -> None:
    with pytest.raises(ValueError, match="36-character"):
        TokenCheck(name, APP)
    with pytest.raises(ValueError, match="36-character"):
        TokenCheck(TENANT, name)


def unsigned(**changes: Any) -> str:
    def part(value: dict[str, Any]) -> str:
        return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()

    return f"{part({'alg': 'none', 'kid': 'key-1'})}.{part(claims(**changes))}."


def signed_with_the_public_key() -> str:
    """The classic trick: HS256 with the public key, which anyone has, as the secret. Built by hand: PyJWT will not."""
    import hmac

    def part(value: bytes) -> str:
        return base64.urlsafe_b64encode(value).rstrip(b"=").decode()

    public = KEY.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    body = f"{part(json.dumps({'alg': 'HS256', 'kid': 'key-1'}).encode())}.{part(json.dumps(claims()).encode())}"
    return f"{body}.{part(hmac.new(public, body.encode(), hashlib.sha256).digest())}"


def altered() -> str:
    head, _, signature = token().split(".")
    other = token(oid=APP).split(".")[1]
    return f"{head}.{other}.{signature}"


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param(None, id="no token"),
        pytest.param("", id="empty"),
        pytest.param("not.a.token", id="rubbish"),
        pytest.param(unsigned(), id="no signature"),
        pytest.param(signed_with_the_public_key(), id="HS256 with the public key"),
        pytest.param(token(key=OTHER_KEY), id="signed by another key"),
        pytest.param(token(kid="unknown"), id="a key Microsoft does not publish"),
        pytest.param(altered(), id="claims changed after signing"),
        pytest.param(token(iss=f"https://login.microsoftonline.com/{APP}/v2.0"), id="another tenant's issuer"),
        pytest.param(token(iss=f"https://sts.windows.net/{TENANT}/"), id="a v1 token"),
        pytest.param(token(aud=TENANT), id="for another app"),
        pytest.param(token(aud=[APP, TENANT]), id="for this app and another"),
        pytest.param(token(exp=int(time.time()) - 600), id="expired"),
        pytest.param(token(nbf=int(time.time()) + 600), id="not yet valid"),
        pytest.param(token(exp=...), id="no expiry"),
        pytest.param(token(nbf=...), id="no nbf"),
        pytest.param(token(aud=...), id="no audience"),
        pytest.param(token(iss=...), id="no issuer"),
    ],
)
def test_a_token_that_does_not_verify_is_refused_and_is_not_called_genuine(raw: object) -> None:
    problem = refused(raw)
    assert (problem.code, problem.genuine) == ("token_invalid", False)


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"nonce": NONCE}, "token_invalid"),  # the nonce itself, not the hash MSAL sends
        ({"nonce": ...}, "token_invalid"),
        ({"tid": APP}, "token_invalid"),
        ({"tid": ...}, "token_invalid"),
        ({"amr": ["pwd"]}, "no_mfa"),
        ({"amr": "mfa"}, "no_mfa"),
        ({"amr": ...}, "no_mfa"),
        ({"acct": 1}, "guest"),
        ({"acct": False}, "claim_missing"),
        ({"acct": "0"}, "claim_missing"),
        ({"acct": ...}, "claim_missing"),
        ({"oid": "someone"}, "claim_missing"),
        ({"oid": ...}, "claim_missing"),
    ],
)
def test_a_genuine_token_that_breaks_a_rule_is_refused(changes: dict[str, Any], code: str) -> None:
    problem = refused(token(**changes))
    assert (problem.code, problem.genuine) == (code, True)


def test_an_empty_nonce_never_matches() -> None:
    assert refused(token(nonce=hashlib.sha256(b"").hexdigest()), nonce="").code == "token_invalid"


def test_keys_that_cannot_be_read_refuse_everyone_in_their_own_words() -> None:
    problem = refused(token(), checker(jwt.PyJWKClientConnectionError("unreachable")))
    assert (problem.code, problem.genuine) == ("keys_unavailable", False)


def test_unknown_key_ids_do_not_fetch_the_keys_again_and_again() -> None:
    check = checker()
    for _ in range(5):
        refused(token(kid="unknown"), check)
    assert check._keys.fetches == 1  # type: ignore[attr-defined]


def test_no_refusal_holds_any_part_of_the_token() -> None:
    raw = token(amr=["pwd"])
    problem = refused(raw)
    said = f"{problem} {problem!r} {problem.__cause__}"
    for secret in (*raw.split("."), OID, "buyer@example.com"):
        assert secret not in said
    assert problem.__suppress_context__ or problem.__context__ is None


@pytest.mark.filterwarnings("ignore:response_mode='form_post':UserWarning")
def test_msal_still_sends_microsoft_the_hash_of_the_nonce() -> None:
    """The check compares that hash, so a change in MSAL must show up here and not at a client's first sign-in."""
    msal_client = MsalOidcClient(
        {"authorization_endpoint": "https://example.test/authorize", "token_endpoint": "https://example.test/token"},
        client_id=APP,
    )
    flow = msal_client.initiate_auth_code_flow(scope=["profile"], redirect_uri="https://example.test/callback")
    sent = parse_qs(urlsplit(flow["auth_uri"]).query)["nonce"][0]
    assert sent == hashlib.sha256(flow["nonce"].encode()).hexdigest()
