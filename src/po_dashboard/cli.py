"""Command line: `po-dashboard serve` and `po-dashboard user ...` (ARCHITECTURE §10.1, OPERATIONS §10)."""

from __future__ import annotations

import argparse
import getpass
import logging
import sys
from datetime import datetime
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.orm import Session

from po_dashboard.auth import breakglass, passwords, service
from po_dashboard.config import Settings
from po_dashboard.db.migrate import upgrade
from po_dashboard.db.models import AppUser
from po_dashboard.display import day
from po_dashboard.mail import gmail_auth
from po_dashboard.mail.gmail_connect import connect as connect_gmail
from po_dashboard.mail.gmail_connect import disconnect as disconnect_gmail
from po_dashboard.mail.gmail_connect import save_client
from po_dashboard.mail.graph import GraphError, GraphSource, check_one_mailbox
from po_dashboard.mail.graph_auth import GraphTokens
from po_dashboard.mail.graph_connect import connect_graph
from po_dashboard.ops import backup, logs, offsite, support
from po_dashboard.secrets_store import SecretsError, open_secrets
from po_dashboard.web import create_app


def _ask_new_password(email: str) -> str:
    """A hidden prompt, never an argument, so the password stays out of the shell history."""
    while True:
        first = getpass.getpass("Password: ")
        try:
            passwords.check_rules(first, email)
        except passwords.PasswordRejected as problem:
            print(problem)
            continue
        if getpass.getpass("Again: ") == first:
            return first
        print("The two did not match.")


def _user(db: Session, email: str) -> AppUser:
    user = service.find_user(db, email)
    if user is None:
        raise service.AuthError(f"No account for {email}.")
    return user


def run_user_command(db: Session, args: argparse.Namespace, *, microsoft: bool = False) -> int:
    """Actions at the Mac are recorded in the audit trail with no person attached."""
    if args.user_command == "create-admin":
        if db.scalar(select(AppUser.id).limit(1)) is not None:
            raise service.AuthError(
                "Accounts already exist. Use `user create` to add someone, or `user reset-password`."
            )
        email = service.normalise_email(args.email)
        password = None if microsoft else _ask_new_password(email)
        service.create_user(db, email, "admin", password=password, microsoft=microsoft)
        print(f"Created the admin {email}. Start the app and sign in{' with Microsoft' if microsoft else ''}.")
    elif args.user_command == "create" and microsoft:
        service.create_user(db, args.email, args.role, microsoft=True)
        print(f"Created {args.email}. They sign in with Microsoft.")
    elif args.user_command in ("reset-password", "unlock") and microsoft:
        raise service.AuthError("People sign in with Microsoft here: there are no passwords to reset or unlock.")
    elif args.user_command == "unlink":
        if not microsoft:
            raise service.AuthError("There are no Microsoft accounts to unlink here: people sign in with passwords.")
        service.unlink(db, _user(db, args.email))
        print(f"Unlinked {args.email}. Their next Microsoft sign-in links them again.")
    elif args.user_command == "create":
        _, temporary = service.create_user(db, args.email, args.role)
        print(f"Created {args.email}. Give them this temporary password; it is shown once, works for 72 hours "
              f"and must be changed at first sign-in:\n\n  {temporary}\n")  # fmt: skip
    elif args.user_command == "reset-password":
        temporary = service.reset_password(db, _user(db, args.email))
        print(f"Temporary password for {args.email} (shown once, 72 hours, must be changed):\n\n  {temporary}\n")
    elif args.user_command == "unlock":
        service.unlock(db, _user(db, args.email))
        print(f"Unlocked {args.email}.")
    elif args.user_command == "list":
        for u in db.scalars(select(AppUser).order_by(AppUser.email)).all():
            state = "disabled" if u.disabled_at else ("locked" if u.locked_until else "ok")
            print(f"{u.email}\t{u.role}\t{state}")
    return 0


def run_break_glass(db: Session, action: str, *, microsoft: bool) -> int:
    if not microsoft:
        raise service.AuthError("There is no emergency sign-in here: people sign in with passwords.")
    if action == "open":
        until = breakglass.open_page(db)
        print(f"Open at /sign-in/emergency until {until:%H:%M} UTC. It needs the emergency password and the code.")
    else:
        breakglass.close_page(db)
        print("Closed, and any emergency sign-in has ended.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="po-dashboard")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("serve", help="start the app")
    commands.add_parser("backup-now", help="run the nightly backup now and say how it went")
    backup_cmd = commands.add_parser("backup", help="copy the database and every stored original to a folder")
    backup_cmd.add_argument("--to", required=True, type=Path, help="a folder on this Mac, outside iCloud")
    restore_cmd = commands.add_parser("restore", help="restore a backup into a new, empty data folder")
    restore_cmd.add_argument("backup", type=Path, nargs="?", help="a backup folder; or use --from-restic")
    restore_cmd.add_argument(
        "--from-restic", metavar="REPO", help="a restic repository (nightly backups): a folder, or azure:restic:/"
    )
    restore_cmd.add_argument("--snapshot", default="latest", help="with --from-restic: 'latest' or a snapshot id")
    restore_cmd.add_argument("--password-file", type=Path, help="with --from-restic: the file holding its password")
    restore_cmd.add_argument("--into", required=True, type=Path, help="a data folder that has no database yet")
    user = commands.add_parser("user", help="manage sign-in accounts, at this Mac")
    actions = user.add_subparsers(dest="user_command", required=True)
    actions.add_parser("create-admin", help="the first admin, before anyone has signed in").add_argument("email")
    create = actions.add_parser("create", help="add a person; prints a temporary password")
    create.add_argument("email")
    create.add_argument("--role", choices=service.ROLES, default="buyer")
    actions.add_parser("reset-password", help="print a new temporary password").add_argument("email")
    actions.add_parser("unlock", help="clear a lockout").add_argument("email")
    actions.add_parser("unlink", help="forget a person's Microsoft account (cloud server only)").add_argument("email")
    actions.add_parser("list", help="list accounts")
    emergency = commands.add_parser("break-glass", help="open or close the emergency sign-in page (cloud server only)")
    emergency.add_argument("action", choices=("open", "close"))
    assistant = commands.add_parser("assistant", help="try the assistant in Terminal")
    ask = assistant.add_subparsers(dest="assistant_command", required=True).add_parser("ask", help="ask one question")
    ask.add_argument("question")
    source = ask.add_mutually_exclusive_group(required=True)
    source.add_argument("--synthetic", action="store_true", help="answer from the made-up records in tests/data")
    source.add_argument("--live", action="store_true", help="answer from this app's database, read only (Stage 2)")
    ask.add_argument("--role", choices=("admin", "buyer"), default="buyer")
    bundle_cmd = commands.add_parser(
        "support-bundle", help="counts, times and fixed words about how the app is doing; no document text"
    )
    bundle_cmd.add_argument("--to", type=Path, help="write to this file instead of the screen")
    commands.add_parser("support-judge", help="read a support bundle on standard input and say what needs a look")
    commands.add_parser("reader", help="the reader container's supervisor (Linux only, ARCHITECTURE 18.2)")
    box = commands.add_parser("mailbox", help="connect the Gmail test mailbox, at this Mac")
    boxes = box.add_subparsers(dest="mailbox_command", required=True)
    boxes.add_parser("gmail-client", help="save your Google client id and secret in the Keychain (hidden prompts)")
    connect = boxes.add_parser("connect-gmail", help="sign in to Gmail on Google's page and connect the mailbox")
    connect.add_argument("--days", type=int, default=0, help="also read this many days of older mail (default 0)")
    check = boxes.add_parser("check", help="Microsoft 365: the app reads its own mailbox and is refused another one")
    check.add_argument("--mailbox", required=True, help="the purchasing mailbox the app is set up for")
    check.add_argument("--other", required=True, help="another mailbox in the company, which must be refused")
    link = boxes.add_parser(
        "connect-graph", help="Microsoft 365: run the one-mailbox check, then record the mailbox the app reads"
    )
    link.add_argument("--mailbox", required=True, help="the purchasing mailbox the app is set up for")
    link.add_argument("--other", required=True, help="another mailbox in the company, which must be refused")
    link.add_argument("--days", type=int, default=0, help="also read this many days of older mail (default 0)")
    boxes.add_parser("disconnect-gmail", help="forget the saved Gmail sign-in").add_argument("address")
    return parser


def run_mailbox_command(db: Session, args: argparse.Namespace) -> int:
    """Gmail set-up. Secrets are asked for at a hidden prompt and go straight to the Keychain: never an argument, a
    file or the screen."""
    keychain = gmail_auth.Keychain()
    try:
        if args.mailbox_command == "check":
            return run_graph_check(Settings.from_env(), args.mailbox, args.other)
        if args.mailbox_command == "connect-graph":
            if run_graph_check(Settings.from_env(), args.mailbox, args.other) != 0:
                return 1  # the refusal test did not pass: nothing is recorded (DEC-101 (4))
            box = connect_graph(db, args.mailbox, days=args.days)
            print(f"Recorded {box.address}. Mail from {day(box.read_since)} on will be read.")
            return 0
        if args.mailbox_command == "gmail-client":
            save_client(keychain, getpass.getpass("Google client id: "), getpass.getpass("Google client secret: "))
            print("Saved in the Keychain.")
        elif args.mailbox_command == "connect-gmail":
            print("Your browser will open Google's sign-in page. Sign in with the TEST Gmail account.")
            box = connect_gmail(db, keychain, days=args.days)
            print(f"Connected {box.address}. Mail from {day(box.read_since)} on will be read.")
        else:
            disconnect_gmail(db, keychain, args.address)
            print(f"Disconnected {args.address}. Mail already stored stays.")
    except (gmail_auth.GmailError, GraphError) as problem:
        print(problem, file=sys.stderr)
        return 1
    return 0


def run_graph_check(settings: Settings, mailbox: str, other: str) -> int:
    """The refusal test of ARCHITECTURE §18.5. Exit 0 only if the own mailbox reads and the other one is refused."""
    tokens = GraphTokens(open_secrets(settings), settings.graph_tenant_id, settings.graph_client_id)
    try:
        passed, words = check_one_mailbox(
            GraphSource(mailbox, tokens.current, tokens.renew), GraphSource(other, tokens.current, tokens.renew)
        )
    except (GraphError, SecretsError) as problem:
        print(problem, file=sys.stderr)
        return 1
    print(words, file=sys.stdout if passed else sys.stderr)
    return 0 if passed else 1


def run_backup_command(settings: Settings, args: argparse.Namespace) -> int:
    """backup and restore never start the app and never run migrations, so they are safe on a damaged data folder."""
    try:
        if args.command == "backup":
            report = backup.create_backup(settings, args.to)
            print(f"Backed up to {report.folder}: the database and {report.files} stored originals, checked.")
        elif args.from_restic is not None:
            password = args.password_file or offsite.password_file(settings)
            repo = offsite.repository(settings, args.from_restic)
            report = offsite.restore_from_restic(repo, password, args.into, args.snapshot)
            print(f"Restored {report.files} stored originals and the database into {args.into} from the latest copy.")
        elif args.backup is None:
            print("Name a backup folder, or use --from-restic.", file=sys.stderr)
            return 1
        else:
            report = backup.restore_backup(args.backup, args.into)
            print(
                f"Restored {report.files} stored originals and the database into {args.into}. Start the app with "
                f"PO_DASHBOARD_DATA={args.into} to use it."
            )
    except (backup.BackupError, offsite.OffsiteError) as problem:
        print(problem, file=sys.stderr)
        return 1
    return 0


def run_backup_now(settings: Settings) -> int:
    """The nightly backup, on demand (check E1, so the restore drill need not wait for 02:30): the same job and status
    record as the nightly one. It prints fixed words and counts, never restic's own output."""
    if settings.backup_repo is None:
        print("Nightly backups are not set up here: PO_DASHBOARD_BACKUP_REPO is not set.", file=sys.stderr)
        return 1
    status = offsite.run_nightly(settings, datetime.now().astimezone())
    if status.last_error is not None and status.last_success != status.last_attempt:
        print(f"The backup did not work: {status.last_error}", file=sys.stderr)
        return 1
    print(f"Backed up. {status.snapshots} copies are kept; the banner will show no backup warning.")
    return 0


def run_assistant_command(settings: Settings, args: argparse.Namespace) -> int:
    """`--synthetic` (REQ-AS-09): the made-up records, no database. `--live` (Stage 2): this app's database through the
    read-only adapter. The model is the configured one, and is asked only when the rules cannot decide."""
    from po_dashboard.assistant.backend import RecordsBackend, SyntheticBackend
    from po_dashboard.assistant.contracts import Role
    from po_dashboard.assistant.graph import Assistant
    from po_dashboard.assistant.guards import TracingEnabled
    from po_dashboard.assistant.live import LiveBackend

    live: LiveBackend | None = None
    try:
        backend: RecordsBackend
        if args.live:
            live = LiveBackend(upgrade(settings))
            backend = live
        else:
            backend = SyntheticBackend.from_file()
        got = Assistant(backend, settings=settings).ask(args.question, Role(args.role))
    except (TracingEnabled, ValueError) as problem:
        print(problem, file=sys.stderr)
        return 1
    finally:
        if live is not None:
            live.close()
    print(got.text)
    calls = got.trace.model_calls
    print(f"\n[{got.trace.seconds:.2f} s in the steps; {len(calls)} model call(s), {got.trace.model_seconds:.1f} s]")
    return 0


def run_server(app: FastAPI, settings: Settings) -> None:
    """The visitor's address is the one the proxy on this machine gives, and only that proxy is believed: the limit on
    sign-ins and the audit trail rest on it, so it is written here and not left to uvicorn's default."""
    logs.no_words_on_stderr()
    uvicorn.run(
        app, host=settings.host, port=settings.port, access_log=False, log_config=None,
        proxy_headers=True, forwarded_allow_ips="127.0.0.1",
    )  # fmt: skip


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    if args.command == "reader":  # the reader container: no settings, no database, no secrets (ARCHITECTURE §18.2)
        from po_dashboard.intake import reader_service

        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
        sys.exit(reader_service.serve())
    if args.command == "support-judge":  # reads a bundle from standard input; touches no data
        sys.exit(support.judge_main(sys.stdin.read()))
    settings = Settings.from_env()
    if args.command == "support-bundle":
        engine = upgrade(settings)
        try:
            support.write(settings, engine, args.to)
        finally:
            engine.dispose()
        return
    if args.command == "assistant":
        sys.exit(run_assistant_command(settings, args))
    if args.command in ("backup", "restore"):
        sys.exit(run_backup_command(settings, args))
    if args.command == "backup-now":
        sys.exit(run_backup_now(settings))
    engine = upgrade(settings)
    if args.command == "serve":
        logs.configure(settings.data_dir)
        app = create_app(settings, engine, start_scanner=True)
        run_server(app, settings)
        return
    try:
        with Session(engine) as db:
            if args.command == "break-glass":
                code = run_break_glass(db, args.action, microsoft=settings.microsoft_sign_in)
            elif args.command == "mailbox":
                code = run_mailbox_command(db, args)
            else:
                code = run_user_command(db, args, microsoft=settings.microsoft_sign_in)
    except (service.AuthError, passwords.PasswordRejected) as problem:
        print(problem, file=sys.stderr)
        code = 1
    finally:
        engine.dispose()
    sys.exit(code)
