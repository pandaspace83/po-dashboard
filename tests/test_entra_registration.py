"""The app registration the client's administrator creates for signing in (TC-OPS-25; ARCHITECTURE 19.3; PT-B.2.5). It
asks Microsoft for no more than the app's code uses, and its steps turn on what the design relies on."""

from __future__ import annotations

import json
import re
from pathlib import Path

from po_dashboard.auth import microsoft

AZURE = Path(__file__).resolve().parents[1] / "deploy" / "azure"
GRAPH = "00000003-0000-0000-c000-000000000000"
# Microsoft Graph's delegated permission ids, as its permissions reference lists them
PERMISSIONS = {
    "openid": "37f7f235-527c-4136-accd-4a02d197296e",
    "profile": "14dad69e-099b-42c9-810b-d002981feec1",
    "email": "64a6cdd6-aab1-4aaf-94b8-3cc8405e90d0",
}


def _app() -> dict:
    return json.loads((AZURE / "entra-app.json").read_text())


def test_the_registration_is_for_one_tenant_and_one_return_address_the_app_answers() -> None:
    app = _app()
    assert set(app) == {"displayName", "signInAudience", "web", "isFallbackPublicClient", "requiredResourceAccess",
                        "optionalClaims"}, "nothing else is asked for: no role, no exposed API, no secret"  # fmt: skip
    assert app["signInAudience"] == "AzureADMyOrg" and app["isFallbackPublicClient"] is False
    assert set(app["web"]) == {"redirectUris", "implicitGrantSettings"}
    assert app["web"]["redirectUris"] == ["https://po.yourcompany.example" + microsoft.CALLBACK_PATH]
    assert not any(app["web"]["implicitGrantSettings"].values()), "no token is ever sent in an address"


def test_the_registration_asks_to_sign_people_in_and_for_nothing_more() -> None:
    (resource,) = _app()["requiredResourceAccess"]
    assert resource["resourceAppId"] == GRAPH
    assert all(access["type"] == "Scope" for access in resource["resourceAccess"]), "delegated only"
    assert sorted(access["id"] for access in resource["resourceAccess"]) == sorted(PERMISSIONS.values())
    assert set(microsoft.SCOPES) <= set(PERMISSIONS)


def test_the_registration_asks_for_the_two_claims_the_token_check_needs() -> None:
    claims = _app()["optionalClaims"]
    assert set(claims) == {"idToken"}
    assert sorted(claim["name"] for claim in claims["idToken"]) == ["acct", "amr"]


def test_the_steps_turn_on_assignment_and_a_second_factor_and_name_the_secrets_the_app_reads() -> None:
    steps = (AZURE / "SIGN_IN.md").read_text()
    assert '"appRoleAssignmentRequired": true' in steps and "Grant admin consent" in steps
    assert "Require multifactor" in steps and "do not create a client secret" in steps
    for name in (microsoft.CERT_KEY, microsoft.THUMBPRINT_KEY, "break-glass-code-secret"):
        assert name in steps, name
    # the app takes the thumbprint as plain hexadecimal, so the command strips the colons openssl prints
    assert re.search(r"-fingerprint -sha1 \| sed 's/\.\*=//; s/://g'", steps)
