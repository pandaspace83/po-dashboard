"""Mail sources (PD-3.1). Read-only by design (DEC-07)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from po_dashboard.db.mail import Mailbox
from po_dashboard.mail.folder import FolderSource
from po_dashboard.mail.gmail import GmailSource
from po_dashboard.mail.gmail_auth import AccessTokens, Keychain, Secrets
from po_dashboard.mail.graph import GraphSource
from po_dashboard.mail.graph_auth import GraphTokens
from po_dashboard.mail.source import MailSource
from po_dashboard.secrets_store import open_secrets

if TYPE_CHECKING:
    from po_dashboard.config import Settings


def open_source(
    mailbox: Mailbox, secrets: Secrets | None = None, *, unread_only: bool = False, settings: Settings | None = None
) -> MailSource:
    """The reader for a mailbox row. Microsoft 365 reads one mailbox (GL-4). Secrets come from the store the profile
    calls for (§18.4) when `settings` is given, else the Keychain."""
    if secrets is None and settings is not None:
        secrets = open_secrets(settings)
    if mailbox.provider == "folder" and mailbox.location:
        return FolderSource(Path(mailbox.location))
    if mailbox.provider == "gmail":
        tokens = AccessTokens(mailbox.address, secrets or Keychain())
        return GmailSource(tokens.current, tokens.renew, since=mailbox.read_since, unread_only=unread_only)
    if mailbox.provider == "graph":
        tenant, client = (settings.graph_tenant_id, settings.graph_client_id) if settings else (None, None)
        graph = GraphTokens(secrets or Keychain(), tenant, client)
        return GraphSource(mailbox.address, graph.current, graph.renew, since=mailbox.read_since)
    raise NotImplementedError(f"no reader for the {mailbox.provider} provider yet")
