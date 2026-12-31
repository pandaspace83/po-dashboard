# PO Dashboard

A purchasing dashboard that keeps the data on the client's own machine. It watches a company's purchasing mailbox for
vendor replies to purchase orders (acknowledgements, shipment notices, invoices), reads them with a model, lets a person
accept each one, and tracks every PO line from sent to closed. It raises in-app alerts for lines that need a follow-up
with the vendor. It never sends, moves or deletes mail. It is used from a browser; it is not on the public internet.

Python (FastAPI, SQLite), server-rendered pages with HTMX. The model is Ollama with `qwen2.5:14b-instruct` on the owner's
Mac, and Claude through the same gateway once the client approves it in writing (DEC-98). Built on macOS; the pilot (the
client's own PC) and production (a server in the client's account) run it as a Linux container (DEC-97).

> **Status, 2026-12-05: Phases 0 to 5, Phase 8 (customer orders) and Phase 9 (the assistant) are built; the model met its
> targets (PD-4.7, 2026-11-27) and the client demo ran on real mail (2026-12-02). The go-live plan's portability work
> (GL-4: container, Microsoft 365 connector, Claude adapter, encrypted backups, Linux CI) is done, and the pilot's install,
> checklist and support from home are built (GL-5); what needs the client's PC waits for the client visit. Still ahead:
> the bake-off (GL-2), Phase 10 on the pilot (GL-6), the cloud server (GL-7) and automatic acceptance (GL-8).** The table
> below is updated at the end of every phase, and the detail is in [docs/PLAN.md](docs/PLAN.md).

## What it is for

The company's own system (QuickBooks) holds the records. This app is an **early warning** on top of it. It catches what
a vendor said by email, shows which PO lines are late, short, slipped or unanswered, and tells the purchaser before they
would notice on their own. It is judged by whether it helps with that, not by whether it keeps records. It never
connects to QuickBooks: everything it knows comes from the mailbox, and uploads are an optional extra (DEC-88).

## Scope

**In version 1**
- Purchase orders and vendors, entered by hand, imported from CSV or Excel, or loaded from a QuickBooks "Open POs" report.
- Customers and the purchase orders they send RaceSpec (a separate workflow, DEC-56): entered by hand or imported from CSV or Excel, with revisions a person approves. QuickBooks sales invoices can be uploaded and kept (nothing is connected to QuickBooks), and the app matches them to the customer POs by plain rules; the screens that show the results are next.
- One shared purchasing mailbox, read-only (Gmail for the build, the company's own system at go-live).
- Reading each email and attachment (PDF, scan, spreadsheet, Word) into acknowledgement, shipment and invoice facts.
- A review queue where a person accepts, edits or rejects every extracted document before it changes a PO.
- Line status computed from accepted facts; a dashboard, an open-items report and a CSV export.
- Alerts and drafted follow-up messages that a person sends. Sign-in with roles, an audit trail, and backup and restore.

**Not in version 1**
- Sending, moving or deleting mail: the app only ever reads (DEC-07). Automatic vendor email is a later decision.
- Telemetry, or any AI provider or host the client has not approved. Hosting is the client's own: a pilot on their PC,
  then a server in their account (DEC-97); document text goes only to the AI provider they approve in writing (DEC-98).
- More than one mailbox, carrier look-ups, and automatic acceptance of what the model reads (Phase 10 adds it after a
  measured gate, DEC-96).

## Approach

- **Spec first.** Requirements, decisions, architecture and a phased plan are written and agreed before code, and each
  phase starts by bringing the documents in line with what really happened.
- **A person accepts everything, until it is measured.** The model is the best local option, not a certain one, so
  nothing it reads changes a PO until someone accepts it (DEC-08). It never guesses a PO. From Phase 10 the app takes
  on a kind of decision only after it has matched a person's decisions in shadow mode, with an off switch, a daily
  summary and a way to take any of it back (DEC-96). Every AI step stays inside the client's approved boundary,
  checked by code, reversible and audited (DEC-89, DEC-98).
- **Documents are data.** Email and attachment text is fenced in every prompt and never acts as an instruction (DEC-09);
  the reading of each file runs in a separate, sandboxed process with limits (DEC-53), because hostile files are expected.
- **Private by design.** The app runs on the client's own machine, then on a server in the client's own account, and
  every paid account is the client's (DEC-97, DEC-100). Document text goes only to the AI provider the client approved in
  writing; until then nothing but made-up data leaves the machine (DEC-98). The document reader never runs without its
  sandbox (DEC-101). This repository holds code, documents and made-up test data only.
- **Measured, not assumed.** A golden set of about 100 made-up documents scores the model against targets, and a test
  record lists every test case with its evidence, including the defects found and how each was fixed.

## Where it stands

| Phase | What | State |
|---|---|---|
| 0 | The app shell, set-up script and commit guard | Done |
| 1 | Sign-in, purchase orders, vendors, imports, line status, dashboard, audit trail | Done |
| 2 | The golden set and the scoring code | Done (the full model score comes with Phase 4) |
| 3 | Mail sources, storing and reading documents, the scanner, Gmail, the Mailboxes screen | Built; the Gmail check with the real account is the owner's last step |
| 4 | Reading documents with the model, matching, validation, the review queue | Built and tested, including a stub model that obeys planted instructions (PD-4.6, DEC-73). The 14b model met every target on the golden set (PD-4.7, prompt v3, 2026-11-27) and ran on real mail in the client demo (2026-12-02) |
| 5 | Alerts and follow-up | Built (PD-5.0 to PD-5.5): the rules engine is built (PD-5.1: six vendor rules kept as stored alerts, one late test shared with Open items, run after each accept or entry and hourly) and drafted messages (PD-5.3). The thresholds page is built (PD-5.1b, admin Settings). The Follow-ups screen is built (PD-5.2). The dashboard strip, health banner and accessibility tests are built (PD-5.4, PD-5.5). Phase 5 is complete |
| 6 | The company's mail system, the office Mac, running for real | Replaced by the go-live plan (DEC-97): a pilot on the client's PC, then a server in the client's account. Its parts are in GL-4 and GL-5 below |
| 7 | A second machine, the final audit, release | The audit was refreshed 2026-12-05; the release is the first tag (GL-5, after the client visit) |
| GL-1 to 4 | Go-live plan: decisions, security fixes before any pilot, portability (container, reader container, Microsoft 365 connector, Claude adapter, nightly encrypted backups, Linux CI, tagged-image release) | Done (GL-2, the bake-off, waits for the client's account) |
| GL-5 | Pilot go-live on the client's PC | Built and rehearsed on the Mac: checklist, install script, support from home. The visit itself is next |
| GL-6 to 8 | Phase 10 on the pilot, the cloud server, automatic acceptance | Not started. The cloud server's design is approved (PT-B.0, ARCHITECTURE §19, 2026-12-15); its template is built (PT-B.1) and its sign-in and front door are built (PT-B.2: Microsoft sign-in, break-glass, Caddy, the registration steps, the browser proof and the security review done); backups and monitoring are planned and approved (PT-B.3): restic built from source and the fence changed (PT-B.3.1), the app backs up to Azure, proved against Azure's storage emulator (PT-B.3.2; its templates: PT-B.3.3; its runbook: PT-B.3.4), PT-B.3.5 (security review) next; nothing is deployed |
| 8 | Customer orders: customer POs reconciled against QuickBooks sales invoices (asked for 2026-11-12, built before Phase 4 resumes) | Built on synthetic records (PD-8.0 to 8.7): customers, customer POs, the QuickBooks sales import, the matching engine, the screens and exception queue. Not yet tried on a real export (OPEN-22); customer POs by email wait for Phase 4 (PD-8.8) |
| 9 | The assistant: questions about the records, with sources (asked for 2026-11-12) | Stage 1 built and reviewed by the owner (PD-9.0 to PD-9.7): try it with `po-dashboard assistant ask "<question>" --synthetic`. Stage 2 built (PD-9.8 to PD-9.12, DEC-77): the Assistant page in the top bar answers from the live records, read only, with each source and email linked; vendor performance on each vendor's page; security review done and the 14b timed run passed 106 of 107 (PD-9.13). Searching email text is PO Dashboard 2.0 |
| 10 | Email only: each email read completely, vendors and customers learned from email, one order file per PO kept right by a loop (splits, copies, gaps), learned rules from corrections, a local resolver agent, then decisions the app takes by itself after a measured gate (owner, 2026-12-02) | First part built for v0.1.2 (DEC-115), not yet released: vendors learned from our own forwarded POs, Unmatched documents matched again by themselves, one press for clean documents, a vendor's part numbers remembered after one Yes, and a silent record of what the app would have accepted. The rest is planned (DEC-88 to DEC-96) |

## The documents

| Document | What it is |
|---|---|
| [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) | What the app must do |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Decisions made and questions still open |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How it is designed |
| [docs/PLAN.md](docs/PLAN.md) | The build order and its status, task by task |
| [docs/SCORING.md](docs/SCORING.md) | How the model is scored |
| [docs/AUDIT.md](docs/AUDIT.md) | Each requirement against what was built |
| [docs/OPERATIONS.md](docs/OPERATIONS.md) | Running it day to day, and when it breaks; the pre-deployment checklist (§17) and support from home (§18) |
| [docs/ADMIN_STEPS.md](docs/ADMIN_STEPS.md) | What the client's administrator sets up (Microsoft 365, the AI account); for the cloud server's sign-in, [deploy/azure/SIGN_IN.md](deploy/azure/SIGN_IN.md) |
| [docs/TAILSCALE.md](docs/TAILSCALE.md) | The pilot's private access, and optional support access |
| [docs/PROMPTS.md](docs/PROMPTS.md) | Every prompt the app sends to a model, and the standards and reviews that govern the work |
| [docs/ENGINEERING_REVIEW.md](docs/ENGINEERING_REVIEW.md) | The review against an engineering checklist |
| [docs/BUILD_HISTORY.md](docs/BUILD_HISTORY.md) | How it was built, with dates |
| [test-evidence/](test-evidence/) | The test record: cases, defects, sign-off |

## Run it

macOS only for now. You need [uv](https://docs.astral.sh/uv/), [Ollama](https://ollama.com) and Tesseract (for scanned
documents).

```sh
scripts/setup.sh                                  # installs dependencies; states the 9 GB model size and asks before downloading
uv run po-dashboard user create-admin you@example.com   # the first person who can sign in, with a password prompt
uv run po-dashboard serve                         # http://127.0.0.1:8000
```

To check a change: `uv run ruff check . && uv run mypy && uv run pytest`. The same checks run on GitHub for every push.

This repository is public: it holds code, documents and synthetic test data only. It is published to be read, not reused:
see [LICENSE](LICENSE).
