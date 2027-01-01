# PO Dashboard: Plan and To-Do

> **Status, 2026-12-05:** GL-1, GL-3 and GL-4 are done (GL-4's first green Linux run on GitHub: run 47231195813, then green again after the 2026-12-04 dependency clean-up). GL-5 is built as far as it can be without the client: the checklist, install script, the Mac rehearsal of its parts D and E, the administrator's steps, the scheduled task and Tailscale scripts, and support from home (OPERATIONS §17 and §18). **Everything that needs the client's PC or people waits until the owner says they are at the client (owner, 2026-12-05):** the hour at the PC, the first install, the first tag, the soak. In between: housekeeping (this review). Still ahead: GL-2 (bake-off, needs the client's account), GL-6 (Phase 10 on the pilot), GL-7, GL-8.

> **Status, 2026-11-23:** Phases 0 to 3 and Phase 5 are built. **Phase 4 is built except PD-4.7** (the 14b scoring run: its script is built and checked without the model, 11/23;
> the 14b run is overnight); PD-4.9
> (DEF-026, emailed POs get a date sent) is done. Gmail end to end on synthetic mail (PD-4.8) and drafted follow-ups (PD-5.3) are done. **Phase 8** is built
> except PD-8.8. **Phase 9, the assistant: Stage 1 is built and reviewed** (PD-9.0 to PD-9.7); **Stage 2 is
> built** (PD-9.8.0 to PD-9.14; its 14b run, 11/20, 106 of 107). **Order (owner, PD-9.7 review, 2026-11-13, DEC-74), replacing the order of 2026-11-12:** (1) PD-4.9, emailed POs
> get their date sent (done). (2) Phase 5, alerts and follow-ups (PD-5.0 to PD-5.5, all done 2026-11-16). (3) The
> assistant's Stage 2 on live records (PD-9.8.0 to PD-9.13), code first, its 14b runs overnight (owner, 2026-11-16;
> done 2026-11-20).
> (4) PD-4.7, the 14b model measured on the golden set. (5) Phase 6 (Outlook, the production
> laptop) and PD-8.8. **Gate:** PD-4.7 must run before any real mail is read or Outlook is connected (DEC-13). The
> deferred list below waits until the front end, backend and AI layer are finished; PD-4.7 is taken out of it by the
> order above.
> **Sources:** [REQUIREMENTS.md](REQUIREMENTS.md), [ARCHITECTURE.md](ARCHITECTURE.md), [DECISIONS.md](DECISIONS.md).
>
> **Status, 2026-12-02:** PD-4.7 passed (prompt v3, 11/27). The client demo ran on 12/02 on real mail and closed PO 8097
> end to end; its misreads are DEF-039 to DEF-042. **Next: Phase 10, email only (owner, 2026-12-02, DEC-88 to DEC-96),
> below.** The app will not read QuickBooks; it learns our POs, vendors, customers and splits from forwarded email, and
> automates step by step inside fixed safety lines (DEC-89). Where Phase 6 (the client's mail system and machine) and
> PD-8.8 fall in that order is set at PD-10.0.
> **Go-live route (owner, 2026-12-02, DEC-97 to DEC-102):** a pilot on the client's own PC, then a cloud server in the
> client's account; Claude as the AI provider after a bake-off and the client's written approval; closure stays billed in
> full. See "Go-live plan" below; it replaces Phase 6's office-Mac route.

**Markers:** `[x]` done, `[~]` partly done, `[ ]` open, `[-]` superseded by a later decision (the note says which); it is not built and is not wanted.

**How this file works.** Each task has an ID (`PD-3.2`) and a checkbox. Phases run in order and each ends with a demo
or a test run you can check. Nothing is built until you approve the plan; after that I tick tasks as they are done and
update [AUDIT.md](AUDIT.md), the status table in the [README](../README.md) and the status line above at the end of each phase. A phase that needs an answer from [DECISIONS.md](DECISIONS.md)
§2 says which.

**Documentation first (DEC-25).** Every phase starts with a `PD-n.0` task, before any code: bring the docs in line with
what really happened, ask the owner every OPEN question the phase needs, write down any design it needs, then get the
go-ahead (including the README's status table, which is the public front page). A task is ticked only after it has been run for real, not just written.

**Models.** Design and scoring work (the Phase 1 sign-in design, Phase 2 scoring design, Phase 6 security check, the final audit) suits Opus.
The rest is following this plan, which suits Sonnet. I will say before each switch.

## Deferred until the front end, backend and AI layer are finished

*The owner, 2026-11-12: finish the build first, then come back to these. Each stays unticked where it sits in the plan;
this list gathers what the plan already marks as skipped or waiting for the owner.*

- PD-4.7: the golden set through the whole pipeline on the 14b model, with PD-2.5's first score. **Moved back into the
  order at PD-9.7 (DEC-74): after Phase 5; since 2026-11-16 straight after the assistant's Stage 2.** Until it runs, the
  model's accuracy is not measured; a person accepting every document (DEC-08) is the safeguard.
- TC-MAIL-28 (PD-3.7): the owner's check of the Mailboxes screen with the real Google account.
- PD-1.10a.4: the owner's check of the QuickBooks load ([BROWSER_CHECK_QUICKBOOKS.md](../test-evidence/BROWSER_CHECK_QUICKBOOKS.md)).
- PD-1.13: the owner's first test cycle with the workbook.
- PD-1.9d step 15: the 31-minute idle sign-out, by hand.
- PD-0.5: CI's first run, on the first push (the owner's call).

## Phase 0: Skeleton

*Needs: nothing open. macOS only (DEC-18); the repository is public (DEC-19) and the licence is chosen (DEC-23). No GitHub remote exists yet; pushing is the owner's call.*

- [x] PD-0.1 Create the Git repository locally (not pushed); first commit contains these docs.
- [x] PD-0.2 `pyproject.toml` with uv, Ruff, pytest; the folder layout from ARCHITECTURE §14.
- [x] PD-0.3 `scripts/setup.sh` for macOS: Python, dependencies, checks for Ollama and Tesseract, states the 9 GB
  model size and asks before pulling it.
- [x] PD-0.4 A page that starts and shows "PO Dashboard" and the health strip.
- [~] PD-0.5 CI on GitHub Actions: Ruff and the fast tests on every push (once the repo is on GitHub). **Written 2026-11-11** (`.github/workflows/ci.yml`: lock check, locked install, ruff, strict mypy, all tests, the real-documents guard over every tracked file, the test-record check; `.github/dependabot.yml`). It has not run, because nothing is pushed. Actions are pinned by major version; pin them to commit SHAs on the first push. On the first push also turn on branch protection with the CI check required.
- [x] PD-0.6 A pre-commit check that refuses `.eml`, PDFs, databases and `.env` outside `tests/data/` (RISK-07).

**Demo:** `scripts/setup.sh && uv run po-dashboard serve` opens an empty app at http://127.0.0.1:8000.

## Phase 1: Sign-in, ledger, status engine and dashboard (no mailbox, no AI)

*Needs: OPEN-08 answered (DEC-24). OPEN-10 is answered (DEC-28), so the allowed names and HTTPS are settings from the start. The 6-digit code is paused (DEC-34). DEC-26, DEC-27 and DEC-32 are for the owner to confirm. Built in the order below, agreed 2026-11-04, so task numbers are not in numeric order.*

- [x] PD-1.0 Documentation pass (DEC-25), and the Phase 0 bugs it found.
- [x] PD-1.9a The sign-in design, on Opus: ARCHITECTURE §10.1.

**Step 1: sign-in first, so every later page sits behind it.**

- [x] PD-1.1a Database plumbing: SQLAlchemy, Alembic, WAL, an owner-only data folder, and only the tables sign-in needs
  (`app_user`, `session`, `recovery_code`, `audit_log`).
- [x] PD-1.9b Sign-in core: argon2id, sessions, lockout, temporary passwords, the last-admin rule, audit, and the
  `po-dashboard user` commands (`create-admin`, `create`, `reset-password`, `unlock`, `list`). **The 6-digit code, recovery
  codes and the Keychain sealing key are paused (DEC-34)**; they are added when a second factor is settled.
- [x] PD-1.9c Sign-in web: the default-deny gate, the sign-in and change-password pages (the code and enrol pages are paused), CSRF, Host and
  Origin checks, security headers, and the admin Users screen. `/health` shrinks to up or down. The allowed names and HTTPS are settings from the start (DEC-28).
- [x] PD-1.9d The security tests listed in ARCHITECTURE §10.1 (124 tests pass; the items about the paused second
  factor wait for it), and a run-through by hand in Safari and Chrome, [BROWSER_CHECK_SIGN_IN.md](../test-evidence/BROWSER_CHECK_SIGN_IN.md),
  done 2026-11-04. **Step 15 (the 31 minute idle timeout) was skipped by the owner's choice**; the automated tests cover it,
  and it is to be run by hand at a later stage. Small look-and-feel and behaviour tweaks the owner noticed are to be
  listed and fixed in PD-1.8.

**Step 2: tables.**

- [x] PD-1.1b The ledger tables and migrations for ARCHITECTURE §4, with exact decimals and a currency on each PO (DEC-24). Built: vendors and their domains, POs and lines, acknowledgements, promised-date history, shipments and invoices (migration 0002, 43 tests). The mail, document, extraction and alert tables come with their own phases.

**Step 3: status engine.**

- [x] PD-1.3 The status engine (§5, DEC-36) with unit tests for every row of the table, including short confirmation and
  partial invoice. Built: `ledger/status.py`, 43 tests; each rule was broken on purpose to confirm a test catches it.

**Step 4: PO screens.**

- [x] PD-1.2 Vendors screen; PO entry by hand; CSV import (REQ-PO-01, -02, -04). **Built and tested** (DEC-37; vendors, the entry form, the all-or-nothing CSV import, the PO list and a first PO page that already shows status from the engine; 97 new tests). **Browser check done by the owner in Safari and Chrome, 2026-11-05** ([BROWSER_CHECK_PO_SCREENS.md](../test-evidence/BROWSER_CHECK_PO_SCREENS.md)).
- [x] PD-1.4 Manual acknowledgement, shipment and invoice entry, so the whole life cycle works before any AI. **Built and tested** (DEC-38: three entry forms, history with removal by reason, promised-date slips, price and over-billing flags; 55 new tests, and a real server was driven from Sent to Shipped over HTTP). **Browser check (steps 18 to 27) done by the owner in Safari and Chrome, 2026-11-05.**
- [x] PD-1.5.0 Documentation pass (DEC-25): DEC-39 and OPEN-16 written 2026-11-05; DEC-40 and OPEN-17 answered the same day.
- [x] PD-1.5 PO list and PO detail. *Browser-checked by the owner (steps 28 to 35, 2026-11-05; the timeline fix re-checked 2026-11-06).* **Slice a built 2026-11-05** (list filters with calendars for sent and expected dates, expected date per line with the shipment estimate taking over from the promise, late flags with days late, carrier tracking link; 23 new tests). **Slice b built 2026-11-05:** the Cancelled status, one "Settle lines by hand" form (any lines, one reason; received, closed short, cancelled), reopen with a reason, and a timeline for each line; 12 new tests. **Still to do:** the "Waiting to confirm" batch screen and receipt tables **Dropped 2026-11-05:** the owner does not mark anything received (DEC-39, DEC-43), so the "Waiting to confirm" screen and the receipt tables are not built. Delivery will be inferred from carrier emails (DEC-43, proposed). Original scope: (REQ-DB-02, REQ-INV-04, DEC-39). (a) List filters: status, vendor, date sent, expected date range with calendars. (b) Receiving as a **batch check-off** (DEC-39): one "Waiting to confirm" screen of shipments and invoices, one click for all fine, exceptions only (short quantity, notes or issues); new `receipt` tables; only the lines on a document change. (c) Carrier tracking link per shipment. (d) Line timeline. (e) Late and back-ordered flags, a **Cancelled** status, and the manual settle for the update-the-PO flag. *Started in PD-1.2:* a simple list with search and a PO page with each line's computed status. *Moved to later phases (DEC-40):* the draft chaser and its "draft ready" alert (Phase 5); delivery read from carrier emails (Phases 3 and 4). Until then PD-1.5 only stores the tracking number and shows the link. *Moved to Phases 3 and 4:* arrival and the update-the-PO flag from emails.

**Step 5: dashboard, audit, design.**

- [x] PD-1.6 Dashboard counts, open-items report, CSV export (REQ-DB-01, -03). **Built and tested 2026-11-05** (DEC-42: home tiles that link to the report, an Open items page with a view and vendor filter, CSV download with formula-safe cells; 27 new tests). **Browser-checked by the owner:** steps 36 to 40 of [BROWSER_CHECK_PO_SCREENS.md](../test-evidence/BROWSER_CHECK_PO_SCREENS.md).
- [x] PD-1.7 Audit trail on every change (NFR-03) and its screen (admins). Sign-in events are written from PD-1.9b. **Built and tested 2026-11-05:** an admin-only, read-only Audit page (filter by action, person, what it was about and dates; 50 a page; text never markup) and a guard test that every ledger change leaves a record; 7 new tests. **Browser-checked by the owner:** steps 41 to 44 of [BROWSER_CHECK_PO_SCREENS.md](../test-evidence/BROWSER_CHECK_PO_SCREENS.md).
- [x] PD-1.9e Name, look and feel (DEC-35): RaceSpec Internal Dashboard, light theme, inline icons, logo committed at the owner's say-so, the cursor ready in the first box of every form page. The sign-in and People pages are done.
- [-] PD-1.10 **Superseded by DEC-88 (2026-12-02): the app never reads QuickBooks or its exports; not built.** *Proposed, waiting for OPEN-15:* reconcile with the ERP's export (DEC-41). A folder the app reads, a compare screen, and the update-the-PO flag clearing when the export matches. The export should carry, per PO line: **PO number; line number (or item number); vendor; item or part number; ordered quantity; received quantity; invoiced quantity; open quantity; line status (open, closed, cancelled); closed date; unit price; PO date; the promised or required date**. Nice to have: currency, invoice number, last receipt date, buyer. It must include **closed lines for the period**, not only open ones.
- [x] PD-1.11 Vendor import in a fixed format (DEC-44). **Built and tested 2026-11-05** (an Import vendors button on the Vendors page; creates new, adds to existing, lists bad rows; 23 new tests). **Browser-checked by the owner 2026-11-06** ("we are good with all tests"): steps 45 to 53 of [BROWSER_CHECK_PO_SCREENS.md](../test-evidence/BROWSER_CHECK_PO_SCREENS.md).
- [x] PD-1.10a The QuickBooks starting load (DEC-46) and Excel uploads (DEC-47). *Designed 2026-11-06 on Opus with the owner's answers; Sonnet for the build, Opus for the hostile-file review.* **Go-ahead from the owner 2026-11-06.**
  - [x] PD-1.10a.1 (2026-11-06) Spreadsheet reading: one reader for CSV and .xlsx used by all three uploads, with the limits in DEC-47 and hostile-file tests (zip bomb, entity bomb, macros, formulas without saved values). Adds `openpyxl` and `defusedxml`.
  - [x] PD-1.10a.2 (2026-11-06) Migration 0003: `purchase_order.po_date`, `po_line.customer`. The PO page shows "PO date (QuickBooks)" and "· for <customer>"; Open items and the CSV show the customer.
  - [x] PD-1.10a.3 (2026-11-06) The QuickBooks reader (headings, totals, export date from the name), the preview (to create, waiting for a vendor, already in the app, rounded prices, partly received) held in memory for 15 minutes, and the all-or-nothing create with "received per QuickBooks" entries and audit.
  - [x] PD-1.10a.4 Tests on a made-up report with the same shape as the owner's (headings, totals, spread lines, partly received, a price that cannot be exact, a missing vendor); Claude drives it in Chrome; browser-check steps for the owner. **Done 2026-11-06 except the owner's check:** 50 new tests (28 on the reader, many hostile files); 14 Chrome checks of the load and 51 of the earlier screens pass; the owner's real report read in a dry run with 0 problems (38 POs, 114 lines; counts only). **Waiting for:** [BROWSER_CHECK_QUICKBOOKS.md](../test-evidence/BROWSER_CHECK_QUICKBOOKS.md).
  - [x] PD-1.10a.5 (2026-11-07) Found in the owner's check, step 4: the report sent to **Import CSV or Excel** (the button beside **Load from QuickBooks**) was refused with a list of missing columns. That page now recognises the report and shows the QuickBooks preview; the app's own file on the QuickBooks page is refused with a link to Import. 3 tests; 7 Chrome checks; checklist steps 15 and 16 added.
  - Not in PD-1.10a: closing lines missing from the report (OPEN-20) and the weekly comparison (PD-1.10).
- [x] PD-1.12 Vendor search box (2026-11-06): the vendor drop-down on the New PO form, the PO list filter and the Open items filter is a type-to-search box (`GET /vendors/search`, matches name or email domain), so hundreds of vendors stay quick and the page is not reloaded. Vendor upload now requires an email. Steps 50 to 53 of the browser check.
- [x] PD-1.8 The design pass for every screen, to the web standards in DEC-45. *Opus for 1.8a (the standards); Sonnet for the rest.*
  - [x] PD-1.8a The owner approved DEC-45 on 2026-11-06, unchanged. Date format decided 2026-11-06: MM/DD/YYYY, as in QuickBooks.
  - [x] PD-1.8b HTMX in place (2026-11-06): the pinned file and its checksum test, the CSP-safe settings, the CSRF header, every page boosted, the existing scripts re-attached after a swap, busy buttons, expired session goes to sign-in, background updates do not count as activity.
  - [x] PD-1.8c Tables (2026-11-06): sorting, 50 a page with counts, the heading row kept on screen. PO list, Open items, Vendors, People, Audit.
  - [x] PD-1.8d In place (2026-11-06): fading Saved notes on every form, errors next to their box, filters as you choose, the `/` key, messages read out by screen readers.
  - [x] PD-1.8e (2026-11-06) Home as the exceptions list with "All clear", and the 60-second live counts on Home and Open items.
  - [x] PD-1.8f Phone width and accessibility sweep, one date and time format, the large-data speed test, and the owner's own list of tweaks. Browser check in Safari and Chrome. **Built 2026-11-06 except the owner's tweak list:** Claude ran 51 checks in real Chrome (desktop and phone width, all pass, no script errors or policy violations) and the speed test (slowest page 137 ms on 300 vendors, 1,000 POs, 5,000 lines). **Browser-checked by the owner 2026-11-06** ([BROWSER_CHECK_DESIGN.md](../test-evidence/BROWSER_CHECK_DESIGN.md)): "we are good with all tests". One idea came out of it and is parked below.

- [ ] PD-1.13 The test record and user sign-off (owner, 2026-11-07: "a full test cases document ... for production
  sign off"). *Opus for what the sign-off must cover; Sonnet to keep it up.* **Built 2026-11-07:**
  [test_record.toml](../test-evidence/test_record.toml) holds every test case (83: steps, expected result, the
  automated tests that cover it, the owner's last result), the defect log, and 25 sign-off checks (15 ready now, 10
  waiting for later phases). `scripts/test_record.py` builds [TEST_CASES.md](../test-evidence/TEST_CASES.md),
  [DEFECTS.md](../test-evidence/DEFECTS.md) and [SIGN_OFF.md](../test-evidence/SIGN_OFF.md) from it, and with
  `--workbook` an Excel workbook for a test cycle (Read me, Test cases, Evidence, Defects & retests, Sign-off), which
  stays on this Mac. `scripts/browser_evidence.py` drives Chrome through every browser case from an empty throwaway
  database and saves a screenshot of each result. Its first runs found DEF-002 (a buyer opening an admin address saw
  raw code), fixed the same day. A test keeps the record true. From now on a failure is logged the moment it is found
  (DEC-25 still applies before each phase). **Waiting for:** the owner's first cycle with the workbook. PD-7.2's
  checklist becomes the Sign-off tab.
- [x] PD-1.13a (2026-11-07) Refusals, missing pages and unreadable forms are pages a person can read (DEF-002), not raw
  JSON; a script still gets JSON. 3 tests; TC-WEB-06.

**Parked (owner, 2026-11-06: helpful, not needed now):**

- An **Add and start another** button beside Add vendor (and Create and start another on New purchase order), returning
  to an empty form with a fading "Saved" note. Put aside because vendors will come from the file upload (DEC-44).

**Demo:** enter a PO, add a partial ack, a partial shipment and a partial invoice by hand; the line statuses, the
dashboard and the open-items report follow.

## Phase 2: Synthetic data and the golden set

*Opus for PD-2.1 (the scoring design, written 2026-11-10); Sonnet for PD-2.2 to PD-2.5. Nothing more is needed from
the owner except the go-ahead.*

- [x] PD-2.0 Documentation pass (DEC-25), 2026-11-10. The owner's answers: tax is rare, freight varies, and tariffs
  sometimes come as their own line items (OPEN-11 closed; DEC-48, REQ-INV-06); vendors send every kind of document
  (typed in the email, PDFs, scans, spreadsheets) and write only US English (DEC-49); made-up documents only for now
  (OPEN-09 moved to Phase 6). OPEN-21 (charge lines on POs) was answered the same day: charges are information only. ARCHITECTURE §4, §6 and §13
  brought in line; the test record replaces the Phase 7 checklist.
- [x] PD-2.1 What "correct" means field by field, and the scoring rules: [SCORING.md](SCORING.md). Written and
  approved by the owner 2026-11-10.
- [x] PD-2.2 The seeded generator (`evals/golden/generate.py`): about 100 documents as SCORING.md §5 lists them, each in
  its real form, its text, and its answer file. Two new dev dependencies to write PDFs and scan images: `reportlab` and
  `pillow` (a few MB together). Done 2026-11-10: 100 documents (30 acknowledgements, 22 shipment notices, 25
  invoices, 8 purchase orders, 15 others; 36 emails, 30 PDFs, 12 spreadsheets, 11 scans, 11 automatic notices). The
  same seed gives the same bytes.
- [x] PD-2.3 The golden set committed under `tests/data/golden/` (made up only) with `GOLDEN_SET.md` listing it, and a
  test that the generator rebuilds it exactly from the seed (TC-AI-01). Written to the folder; **not committed
  until the owner asks.**
- [x] PD-2.4 The scoring run `evals/score.py`, starting from the 2026-11-04 trial script. Pulled forward from PD-4.1 so
  the run and the app share one prompt: `extraction/schema.py` (schema v1), `extraction/prompts.py` (prompt v1, the
  document fenced as data, DEC-09), and the model call in `models/llm.py` (local Ollama only). Unit tests for every
  scoring rule with made-up model answers, so they need no model (TC-AI-02, TC-AI-03). Done 2026-11-10. A reply stops
  at 2,048 tokens, so a runaway answer cannot hold the run for minutes.
- [~] PD-2.5 Score `qwen2.5:14b-instruct`: **skipped by the owner, 2026-11-10** ("not worried about knowing exactly how
  fast or slow the model is"). The 14b model wrote about 3 tokens a second on this Mac while it was swapping, which
  made a full two-pass run about 9 hours. What is known: the pipeline works (`evals/score.py --only` on 3 documents,
  7b), and the 14b read ack-01 and ack-06 correctly. No accuracy baseline is set. The first full score and
  `evals/golden_baseline.json` now come with PD-4.7, on the whole pipeline, when Phase 4 is built.

**Demo:** one command prints the score table against T-1 to T-5 (T-5 waits for the validator, PD-4.2).

## Phase 3: Mail sources and intake

*Sonnet for building; Opus for the hostile-attachment review (PD-3.6) before anything real is read. Needs from the owner:
the go-ahead on DEC-51, and, at PD-3.5, a free Google Cloud project and the dedicated Gmail test account (DEC-31),
which holds only synthetic mail. Its address and password never go in the repo, a log or the chat: the owner enters
them. The Review screen and the Unmatched queue are Phase 4 (PD-4.3, PD-4.4): they show extractions, and none exist until
the model is wired in.*

- [x] PD-3.0 Documentation pass (DEC-25), 2026-11-10. OPEN-04 answered (DEC-50: Gmail API, `gmail.readonly`, Google's
  sign-in page); the Mailboxes screen stays in Phase 3; ARCHITECTURE §6 corrected (a charge is never a flag, OPEN-21);
  DEC-51 proposed: how each kind of document is read, the limits, and "only mail after connecting" on first connection.
- [x] PD-3.1 `MailSource` interface, the `mailbox` table (one row in v1, more in v2, DEC-33; Inbox and Sent Items) and the folder provider; contract tests every provider must pass. Done 2026-11-10 (TC-MAIL-01 to 04): migration 0004; a read-only guard that reads the whole app's source (checked by three deliberate breaks); the contract in `tests/mail_contract.py` that Gmail must also pass.
- [x] PD-3.2 Intake: store originals, hashes, dedupe, message and document tables (REQ-IN-04, -05). Done 2026-11-10 (TC-MAIL-05 to 07): `intake/store.py` and `intake/messages.py`, migration 0005. `store_message` does not commit and is not yet called by anything: the scanner loop (PD-3.4) calls it.
- [x] PD-3.3 Text extraction (DEC-51): HTML body, text PDF, OCR, XLSX/CSV, DOCX, quoted-thread marking (REQ-IN-03). Done 2026-11-11 (TC-MAIL-08 to 10): `intake/text.py` (the readers) and `intake/reading.py` (stored, then read, not_read or failed, or waiting if Tesseract is missing). Against the golden set: emails 99.9%, typed PDFs and spreadsheets 100%, scans 98.7% (OCR) of the expected text. New dependencies `pypdf`, `python-docx` and Pillow (now a runtime dependency); Tesseract was already installed. `read_pending` is not yet called by anything: the scanner (PD-3.4) calls it. CI installs Tesseract with Homebrew.
- [x] PD-3.4 The scanner loop with a saved position, one scan at a time, and the crash test. Done 2026-11-11 (TC-MAIL-11 to 14): `scheduler/scanner.py` (fetch, store, read; one transaction per batch holding the messages and the position that covers them), `scheduler/loop.py` (an asyncio task, one scan every 5 minutes, started only by `po-dashboard serve`), the `scan_state` table (migration 0008), and the "Last scan" tile on Home. A scan that overlaps another is skipped; at most 200 messages and 25 documents are handled per scan (a bigger burst carries on 5 seconds later); a real process killed mid-scan loses and repeats nothing. **`BEGIN IMMEDIATE`:** used by the scanner's own write transactions only, and OCR and network work happen outside any transaction; applying it to every request would make page views take the write lock, so the web app is unchanged (`test_speed.py` unaffected). **Moved to Phase 4:** the "model not reachable" waiting state and the cap on extraction work, because nothing calls the model yet; they go in with PD-4.1.
- [x] PD-3.5 The Gmail provider (read-only, DEC-50) and a test that proves it cannot write (REQ-IN-02). **Done 2026-11-11 (TC-MAIL-15 to 18 against a pretend Gmail; TC-MAIL-19 passed on the real test account: both emails read, Gmail untouched). Reconnecting with more `--days` now widens the window and resets the saved scan position.** `mail/gmail.py` (the provider: history-id position, fixed host, GET only, retries with backoff and jitter honouring `Retry-After` for 429, 5xx, connect errors and Google's two 403 rate-limit answers, never for 401 or other 403), `mail/gmail_auth.py` (PKCE, checked `state`, a loopback listener on 127.0.0.1, the Keychain through `keyring`, token refresh), `mail/gmail_connect.py`, and the terminal commands `po-dashboard mailbox gmail-client | connect-gmail | disconnect-gmail` (OPERATIONS §16). A lapsed sign-in marks the mailbox `needs_reconnect` and the scanner leaves it alone. The connect flow runs from Terminal for now; PD-3.7 puts the same functions behind the Mailboxes screen (the callback is then the app's own `/mailboxes/callback`). New dependency: `keyring`. Tests never touch the real Keychain (a fixture refuses it).
- [x] PD-3.6 Hostile-attachment tests: oversize, wrong type, a PDF bomb, a spreadsheet with formulas. **Done 2026-11-11 on Opus (TC-MAIL-20 to 24, DEC-53 decided).** Every reader was probed with made-up hostile files first (BUILD_HISTORY). Fixed: each document is now read by its own process in the macOS sandbox with a 10-minute and 1.5 GB limit (`intake/worker.py`); intake parses headers from raw bytes with the plain parser (the structured one needed over 2 GB for a 0.3 MB Subject); a message with more than 2,000 MIME parts is stored whole and not read; Pillow opens five image formats only and pypdf never runs `jbig2dec`; the Gmail sign-in listener drops a silent connection after 10 s. About 0.1 s more per document.
- [~] PD-3.7 The Mailboxes screen: connect, reconnect, disconnect the one mailbox, show its state and last check, with
  the wording in ARCHITECTURE §7 (REQ-IN-07). **Built 2026-11-11 (TC-MAIL-25 to 27 pass: the tests with a pretend Google, and real Chrome through the whole round trip); the owner's real-Google check TC-MAIL-28 is not run yet, so this is not ticked.** `pages/mailboxes.py` and three templates; admin only, with a Mailboxes link. Connect keeps the one-time `state` and PKCE verifier in memory (10 minutes, once) and shows one plain *Continue to Google* link (a form post or boosted link cannot leave for Google under the page's security policy). Google's return is the app's own `/mailboxes/callback`, a **public route** because the session cookie is `SameSite=Strict` and is not sent on that return; it only accepts a `state` the app issued, then hands over to `/mailboxes/finish`, which needs the admin who started it. One mailbox at a time (DEC-33). Works from a browser on the office Mac only (Google allows an `http` loopback return only); from a laptop or with HTTPS on, the page says what to do. Connect and disconnect are audited. `finish_connect` is now shared with the Terminal command. Not done here: a Home banner when a mailbox needs reconnecting (PD-6.x health banner).

**Demo:** drop the golden `.eml` files in a folder, run the scanner, see every message and attachment stored once.
Then the same through the Gmail test account.

## Phase 4: Extraction, validation, review queue

*Design: ARCHITECTURE §6.1 to §6.4 and DEC-54 (written on Opus in PD-4.0). Sonnet for building, Opus for PD-4.6's
security tests and the PD-4.7 scoring. Tests use a stub model; only PD-4.7 needs the 14b model (about 9 GB of memory,
already downloaded).*

- [x] PD-4.0 Documentation pass (DEC-25), 2026-11-12. The owner's answers: a document from someone other than the PO's
  vendor goes to Review with a tick-to-accept check; documents with no order facts are filed, not queued; a resent or
  revised emailed PO shows its differences and changes nothing; the QuickBooks load skips charge rows (DEC-55, closes
  the check OPEN-21 left). Written: DEC-54 (the pipeline), ARCHITECTURE §4 (the `extraction`, `shipment_tracking` and
  `invoice_charge` tables) and §6.1 to §6.4 (queue, matching, flags, review), the screens in §9. Brought in line:
  AUDIT.md (not updated since Phase 0: 12 requirements met, 22 partly), the test record's swapped PO references,
  DEC-53's table row. DEC-54 confirmed by the owner, 2026-11-12.
- [x] PD-4.0a The tables and the queue (§6.1). **Done 2026-11-12 (TC-QUE-01 to 07: 48 tests, and the Failed documents page checked in real Chrome).** Migration 0009: `extraction` (queue and review columns, `version`), `shipment_tracking`, `invoice_charge`, and a real foreign key from acknowledgements, shipments and invoices to `source_document` (the rebuild SQLite needs for that dropped migration 0006's case-insensitive invoice-number index, which the migration now puts back). `extraction/queue.py` (queue each read document once, claim by one guarded `UPDATE`, recover `running` rows at start, the Failed list with Retry and Dismiss), `extraction/runner.py` (the extractor: no transaction during a model call; model down costs nothing; retries after 1, 5 and 30 minutes then failed; a bad answer fails at once; fixed words only), `extraction/window.py` (about 15,000 characters, quoted earlier messages first, `read_in_part`), the extractor's own loop in the app beside the scanner's, the scanner queueing in the transaction that records the text, and `/documents/failed` with a Home tile. `models/llm.py` now tells `BadAnswer` (not tried again) from a server error, and keeps Ollama's prompt count. The extractor must be given its model call, so no test can reach a real model. Nothing reads a document with the real model yet: PD-4.1 to PD-4.5 build what is done with an answer.
- [x] PD-4.1 The model gateway finished: Ollama's prompt count kept, errors sorted into "try again" and "will fail the
  same way", the health strip's "model not reachable", waiting and failed counts. A test that only `models/llm.py`
  calls the model server (NFR-10). **Done 2026-11-12 (TC-QUE-08).** Most of it was built with PD-4.0a (the prompt count,
  `BadAnswer` against a server error, `ModelUnavailable`, the Home tiles); this task added the source-reading test that
  no module but `models/llm.py` (and the address setting in `config.py`) names the model server, and a test of the
  Home "not reachable" / "reachable" word.
- [x] PD-4.2 The validator (§6.3): every flag, each with a test, named as in the golden set; `value_not_in_source` with
  numbers, US dates and codes (OCR look-alikes equal); `planted_instruction` caught on all 8 golden documents that
  have one and on none of the other 92. **Done 2026-11-12 (TC-VAL-01 to 05: 62 tests).** `extraction/validate.py` (the
  19 flags, pure: the answer, the text and a `Context` in, `Flag`s out, stored as `{flag, level, line, charge, field}`,
  never document text), `extraction/in_source.py` (numbers, US dates and codes in the text; OCR look-alikes equal only
  when the caller says the text came from OCR), `extraction/matching.py` (the §6.2 line rule only, which the flags
  need; PD-4.3 adds the PO and the vendor). All 100 golden answers give exactly their `expected_flags`; altering the
  golden values, 934 of 947 are caught (the rest are numbers or dates found elsewhere in the same text). The golden
  `po_context` now carries each line's unit and last accepted promised date (needed for `unit_differs` and
  `date_changed`); no document or answer changed. **For PD-4.3:** it decides `ocr` (the text step does not record
  it yet) and each line's `open` for the kind of document, and passes `sender_is_vendor`, `po_exists`, the earlier
  extractions and the recorded invoice and tracking numbers.
- [x] PD-4.3 Matching (§6.2): PO number exactly, else the document's other facts (vendor order, tracking and invoice numbers, equal items and quantities: DEC-71), the sender only as supporting evidence, lines by stated number or one equal item; an
  emailed PO's vendor from its recipients; the Unmatched list with the sender's vendor's open POs; the No order facts
  list (including Sent Items that are not POs). **Done 2026-11-12 (TC-MATCH-01 to 06: 29 tests).** DEC-71 confirmed
  by the owner. `extraction/matcher.py` (`decide`, the ledger's inputs to the validator, the two lists, the candidates for
  Unmatched), called by the extractor when it stores an answer, so a read document now ends `waiting`, `unmatched` or
  `no_facts` with its PO, vendor and flags. The vendor order number is read from accepted extractions' saved values (the
  owner's choice over a new column). **Left for later:** scanned PDFs are not told apart from typed ones, so the OCR
  look-alike rule applies to images only (the text step would have to record it); the `read_in_part` flag is still only
  set from the window, not from Ollama's prompt count.
- [x] PD-4.4 The Review screen (§6.4): a message's documents, text beside fields, every field editable, lines beside
  their PO lines with differences and flags, the three ticks, Accept, Reject with a reason, File, Attach to a PO; the
  original served as a download (a PDF or picture may open in the browser's own viewer under a sandbox policy). Home's
  counts gain "waiting for review" and "unmatched" (REQ-DB-01). **Done 2026-11-12 (TC-REV-01 to 06: 12 tests, and the screens checked in real Chrome, 65 of 65).**
  `extraction/review.py` (the lists, the message view, Reject, File, Attach, the original), `pages/review.py` (`/review`,
  `/review/message/{id}`, `/review/{id}/reject|file|attach`, `/review/original/{document_id}`), the templates
  `review.html` and `review_message.html`, a Review link in the top bar, and Home tiles "Waiting for review" and
  "Unmatched". **Accept is not here:** its button is disabled and its form only reloads the page (no token in the address),
  because recording the entry is PD-4.5; the fields are named so PD-4.5 can read them. **Decision for PD-4.5:** the edited
  fields are not saved by anything in PD-4.4; Accept will take them from the form.
- [x] PD-4.5 Accept and reject in one transaction through `ledger/events.py` (acknowledgement, shipment with every
  tracking number, invoice with its charges, a new emailed PO), the document linked, the person named, the model's
  answer and the accepted values both kept; a second Accept refused by `version`; a revised emailed PO shows its
  differences only. The PO's timeline shows each line's source document (REQ-DB-02).
  **Done 2026-11-12 (TC-ACC-01 to 06: 17 tests; the screen is checked in real Chrome by TC-ACC-01).** `extraction/accept.py`
  (`accept`: the ticks the flags need, each line matched again from the form so a typed PO line number assigns it, a
  "Leave out" box per line, then the entry through `ledger/events.py`, whose `record_ack`, `record_shipment` and
  `record_invoice` gained `source_document_id`, every tracking number and the invoice's charges; the extraction keeps
  `answer` as read and `final` as accepted, and the audit names the changed fields, never their values). `POST
  /review/{id}/accept` takes the form as it stands; the page's Accept button is live. An emailed PO whose number is new
  is created with `source = document`, USD unless changed; one that exists lists its differences (quantity, unit, price,
  date, lines added or missing) and cannot be accepted. The PO's timeline links each accepted line to its message.
  **Choices:** a discount charge is typed with a minus sign; an acknowledgement that lists no lines is accepted as
  "acknowledged, no details"; Reject was already built in PD-4.4. **Also:** the `.tuples()` deprecation warnings in the
  extraction code are gone.
- [x] PD-4.5a The QuickBooks load skips charge rows, Shipping and Freight by default and more in a setting, and the
  preview lists them (DEC-55). **Done 2026-11-12 (TC-QB-10, TC-QB-11).** `plan_load` skips a row whose item (the whole
  name, or the part before a colon, ignoring case) is in the `po_charge_items` setting (default `shipping,freight`;
  `Freight Brackets` is goods), lists it in the preview as "skipped: a charge, not goods", and counts it in the load's
  audit. A file of only charges has nothing to create and no error. There is still no screen to edit the setting; it is
  a row in the `setting` table.
- [x] PD-4.6 Pipeline tests with a stub model; security tests with a stub that obeys planted instructions, proving the
  validator, the ticks and the person contain it (Opus). **Done 2026-11-12 (TC-PIPE-01, 02 and TC-INJ-01 to 06: 42
  tests).** `tests/test_pipeline.py`: mail dropped in a folder mailbox goes through the real scanner, text step,
  extractor, matching, pages and ledger, with a stub that reads perfectly; accepting the PO, acknowledgement, PDF shipment
  notice and invoice on Review takes both lines from Sent to Closed, and a second scan or a restart reads nothing again.
  `tests/test_planted.py`: a stub that **obeys** the planted words in the golden set's eight planted documents. A PO
  number they supply reaches no PO; quantities they supply are flagged over the order; Accept needs the tick; what is
  recorded is what the person typed. Also tested: the answer cannot set its own flags or state, answers outside the
  schema never break a page, HTML from the model is shown as text, and through `models/llm.py` the words reach the model
  only inside the fence. **Found and fixed (DEF-022 to 024):** disguised planted words (zero-width characters,
  look-alike letters, letter spacing) were not caught; "this is not an order" filed all eight documents with no flag;
  "this is a purchase order" turned a vendor's email into a new PO waiting for one tick. The owner chose the fixes
  (DEC-73): planted words are never filed out of sight, and a PO counts only from Sent Items or the company's own
  domain. The Review page now says why Accept is not offered (an existing PO, a PO from outside, no vendor, not an order,
  no PO attached). **Left to the person, by design:** a value the planted words supply that is in the text and breaks
  no rule.
- [~] PD-4.7 The golden set through the whole pipeline: each PDF, scan and spreadsheet inside an email from its vendor's
  domain (a "please see attached" body, which must land in No order facts); a database built from each case's
  `po_context`; T-1 to T-5 and seconds per document (NFR-11) on the 14b model (Opus). **Skipped by the owner,
  2026-11-12;** back in the order at PD-9.7 (DEC-74): after Phase 5; moved to straight after the assistant's Stage 2 by
  the owner on 2026-11-16. **The owner's go-ahead, 2026-11-23, in four steps (SCORING.md §7):**
  - [x] (1) The script, checked without the model. **Done 2026-11-23 (TC-AI-04, TC-AI-05).** `evals/pipeline.py`
    builds the folder mailbox and the database in a new folder outside the repo, runs the app's scanner and extractor,
    and scores what the app stored with the text scorer's rules (`evals/score.py` now says which kind of run a report
    and a baseline come from), plus T-5, wrong PO matches, where each document landed, the wrapped emails' bodies and
    NFR-11. `--oracle` stands in for the model with each answer file: all 100 documents in 22 s, every expected flag
    shown (T-5: 0 of 48), no wrong PO, all 53 "please see attached" bodies No order facts, nothing failed; one flag the
    files do not list (`value_not_in_source` on inv-18, a scan).
  - [x] (2) The 14b run, overnight when the Mac is idle: the whole pipeline once, then the text-only score
    (`evals/score.py`, two passes) if it can start before 02:00, so a miss can be placed in reading the file or in the
    model.
  - [x] (3) Record T-1 to T-5 and NFR-11 against their goals. **Done 2026-11-27, all met (see (3g)).** A target missed needs a fix or a written reason before it
    is accepted; then the baseline is set (`--set-baseline`).
    **Prompt v2 run, 2026-11-24 (09:53 to 20:26):** T-1 100% (none wrong), T-2 100%, T-4 0, T-5 0 of 48, no wrong PO;
    **T-3 90.9%, not met** (DEF-032 stays open), and 63 documents over 2 minutes (middle 132.5 s). All 23 lost lines
    were made-up line numbers on the documents that print none, and on inv-19 one paired a line with the wrong PO line
    (DEF-033). **The owner's go-ahead, 2026-11-25 (DEC-80):**
    - [x] (3a) The matcher never pairs a line whose stated number and item point at different PO lines; Review says why
      and Accept refuses until a person types the line (TC-VAL-06, TC-ACC-08).
    - [x] (3b) A new measure in both reports: lines paired with the wrong PO line, goal 0 (TC-AI-08).
    - [x] (3c) Prompt v3 (`PROMPT_VERSION = 3`): the line_no rule and the check before answering clear numbering the
      document does not print.
    - [x] (3d) NFR-11 restated (REQUIREMENTS, SCORING §7, the pipeline report).
    - [x] (3e) A quick check of v3 on 18 documents (the 9 with no line numbers, 3 with the vendor's own numbering, 6
      with real line numbers in each format). **Done 2026-11-25:** T-1 and T-2 100%, no line paired wrongly, no
      control worse; but the 14b still numbered the lines of 6 of the 9 documents that print none.
    - [x] (3f) **The owner's go-ahead, 2026-11-26 (DEC-80 (5)):** a line number counts only when the document prints
      one; checked in code before matching, the model's reply kept (TC-AI-09). On the stored v2 answers T-3 is 100%.
    - [x] (3g) The whole run again on prompt v3 with the check. **Done 2026-11-27** (pipeline 00:43 to 04:10, text only
      to 10:13): whole pipeline T-1 100% (none wrong), T-2 100%, **T-3 100% (252/252)**, no line paired with the wrong PO
      line, T-4 0, T-5 0 of 48, no wrong PO; NFR-11 met (1.5 hours for 50 documents, none over 10 minutes; middle
      113 s, slowest 179 s). Text only: T-3 99.6% (the one miss an OCR quantity), stability 2. Not targets, a little
      lower than v2: promised dates on the company's own POs (89.8%, never used by Accept) and units on invoices that
      print none (85.3%). DEF-032 and DEF-033 closed; `evals/golden_baseline.json` set from the pipeline run.
  - [ ] (4) The test inbox, after the score passes (DEC-78): it holds made-up and real vendor mail. The owner names and
    confirms each real email first (DEC-13), and how the others are kept from being read is settled then. The app reads
    the inbox with the 14b and the owner checks each result in Review; not scored. Until then the app is not run with the
    Gmail mailbox connected.
    **Prepared 2026-11-24 (TC-AI-07):** `scripts/real_mail_check.py`. The owner downloads each real email from the test
    inbox as an `.eml` file (Gmail: Download message) into `real-docs/` (git-ignored) and writes the confirmed file names,
    one per line, in a list; the script copies only those into a throwaway folder mailbox and reads them with the 14b (the
    app is never run with the Gmail mailbox connected, and mail stays read-only, DEC-07). The emails not listed are never
    opened, which is how they are kept from being read. The report shows kinds, states, flags and seconds, no text, and
    keeps the data folder so the owner can open Review on it and check each result. Runs after the PD-4.7 step (2) run.

- [x] PD-4.8 Gmail end to end on synthetic mail (owner's order, 2026-11-12). **Done 2026-11-13: run on the real 14b model through a folder mailbox (TC-GMAIL-01) and through the real Gmail test account (TC-GMAIL-02, owner confirmed Gmail untouched): 23 of 25 documents as expected both times; the two that differ are DEF-025 (open) and a wording difference.** `scripts/gmail_e2e.py` (build, folder, seed, report) and `scripts/gmail_e2e_send.py` (sends the made-up set into the test account with an app password typed at a prompt).
  Real Gmail test account (synthetic mail only, DEC-13, DEC-31), real scanner, real `qwen2.5:14b-instruct`, Review and
  Accept. This is not PD-4.7: no scores, no baseline; it shows the path works with real Gmail and the real model.
  Steps: (a) PD-4.8.0 docs: OPERATIONS runbook for the run, cases below added to the test record. (b) Build
  `scripts/gmail_e2e.py build`: about 10 golden emails written as `.eml` files in the scratchpad (never in the repo) plus
  a one-page send list with the expected result for each: a full ack, a short ack (`qty_below_order`), a price
  difference, a PDF ack, a shipment notice, an invoice, a planted instruction, an unmatched PO number, and a "please see
  attached" with no order facts. The database for them is built from each case's `po_context`. (c) Owner sends or
  imports the files into the test account (the app is read-only and has no send scope, DEC-07). (d) Owner connects the
  account (Mailboxes screen, which also runs TC-MAIL-28), the scanner reads it, the extractor runs the 14b model, and
  every document lands where its answer file says. (e) Check that Gmail is unchanged. (f) Record cases, a `DEF-nnn`
  for any failure, and a browser case in `scripts/browser_evidence.py`. Needs from the owner: the 9 GB model loaded
  (already downloaded), the Google sign-in, and sending the files. Suits Sonnet; any model-behaviour surprise goes to
  Opus. Gate: tests stay with a stub model; only this run uses the 14b model.

**Demo:** the golden mailbox flows to the review queue; accepting documents moves the lines through their statuses.

- [x] PD-4.9 **Done 2026-11-13 (TC-ACC-07; DEF-026 fixed).** (DEF-026, recorded 2026-11-13; the owner: include it) An emailed PO gets its date sent. A PO accepted from an
  email in Sent Items takes its date sent from that email (`received_at`, the office's local date), so the
  no-acknowledgement flag (DEC-22) and its draft (PD-5.3) work for emailed POs; an emailed PO that is not from Sent Items
  keeps none, and the Review page says so. Tests: the date is set, and an accepted emailed PO is flagged after 2 business
  days with no acknowledgement. Small; do it before PD-5.1 (the rules engine needs it) and before any real mail.

## Phase 5: Alerts and follow-up

*Thresholds: the defaults in DEC-22, which the owner will finalise later.*

- [x] PD-5.0 Documentation pass (DEC-25). **Done 2026-11-13.** Questions asked and answered; design in DEC-75 (stored alerts, six vendor rules, Contacted quiet 5 business days, admin Settings page, weekends only). OPEN-14 answered (Microsoft 365) and OPEN-31 clarified the same day. Opus suits PD-5.1 (rules design); the rest suits Sonnet.
- [x] PD-5.1 The rules engine (§8, DEC-75 (8) and (9)), one test per rule and per clear condition. Also: the one late test with its grace on Open items, the thresholds read from `setting` rows (defaults DEC-22), and the engine run after each accept or entry by hand and hourly. **Done 2026-11-16 (TC-ALERT-01 to 05; Chrome 68 of 68).** `rules/alerts.py`, the `alert` table (migration 0011), `ledger/thresholds.py`. The real server's first run on made-up data raised all six rules. The assistant's PO-1020 moved from 1 to 2 days late, because 1 day is now inside the grace.
- [x] PD-5.1b Admin Settings page for the thresholds (DEC-75 (4)), audited, with tests. **Done 2026-11-16 (TC-ALERT-06).** `/admin/settings` in `pages/admin.py`, `settings.html`; saving refreshes the alerts at once.
- [x] PD-5.2 Follow-ups screen: Contacted with a note, Snooze, Dismiss, reopen on change (REQ-FU-02). **Done 2026-11-16 (TC-FU-01 to 04; DEF-027 found and fixed; Chrome 70 of 70).** `/follow-ups` with To do, Waiting and Dismissed tabs; `ledger/followups.py`, `pages/followups.py`, migration 0012 (a note on the alert). Reopen is also a button. The top bar got Follow-ups; Settings and Audit moved into the account menu.
- [x] PD-5.3 Drafted follow-up message (REQ-FU-03), reviewed for tone and accuracy with the owner. **Done 2026-11-13 (TC-DRAFT-01 to 03; tone approved by the owner).** **Pulled forward
  (owner, 2026-11-13); answers:** (1) it lives on the Open items row, a "Draft message" button on a flagged line that opens
  a draft page with Copy; no alert queue, Contacted or Snooze (those stay PD-5.1/5.2). (2) Fixed templates, no model
  (OPEN-29 (a)), filled by plain code from the ledger, editable before Copy, marked DRAFT, never sent (DEC-07, DEC-40).
  (3) Four kinds from the flags that exist: late, no acknowledgement, promised date slipped, and quantity differs
  (the "update the original PO" flag also gets a vendor query asking them to confirm the quantity). (4) The To line is
  the vendor's contact email on record; with none it says "no contact on file: add one on the Vendors page" and the body
  is still shown; an address is never taken from document text. (5) A draft lists PO number, lines, quantities and
  dates only from accepted records. Steps: PD-5.3.0 docs and test cases in the test record; PD-5.3.1 `ledger/drafts.py`
  (templates and the checks, tests); PD-5.3.2 the button and draft page, Chrome evidence (`@case`).
- [x] PD-5.4 Dashboard strip of today's alerts; `scan_stale` and the health banner (NFR-05). **Done 2026-11-16 (TC-HEALTH-01 to 03; Chrome 71 of 71).** `scheduler/health.py` (banner on every page when a mailbox has an error or no good scan for 30 minutes), `/system` health page (reached from the account menu), a Vendor follow-ups tile and a strip by rule on Home.
- [x] PD-5.5 Browser tests with an accessibility check on the main screens (NFR-12). **Done 2026-11-16 (TC-ACCESS-01, 02; Chrome 73 of 73).** axe-core (the `axe-playwright-python` package, run locally) finds no violations on 16 screens and the sign-in page; Tab reaches the skip link and every control with a visible focus mark. The check was shown to fail on a deliberately bad page. **Phase 5 is complete.**

**Demo:** a late line produces an alert; marking it contacted quiets it; a new acknowledgement with a later date
reopens it as a slip.

## Phase 6: The company's mail system, the office Mac, running for real

*Replaced 2026-12-02 by the go-live plan (DEC-97): the office Mac becomes the client's PC for the pilot and a
client-owned cloud server for production. PD-6.1, 6.2, 6.5, 6.6, 6.7 and 6.8 carry over into GL-4 and GL-5; PD-6.3
moves to PD-10.1; PD-6.0a, 6.3a and 6.4 (macOS and office network) are dropped.*

*Needs: OPEN-13(a) (OPEN-14 answered 2026-11-13: Microsoft 365), then the mailbox access from the company's admin; the mailbox is read whole, Inbox and Sent Items (DEC-30). Opus for the access check. This phase comes before the demo on real laptops.*

- [-] PD-6.0 **Superseded by DEC-97 and done inside GL-4: Graph's docs were checked while building the connector (ARCHITECTURE §18.5).** Documentation pass (DEC-25). Verify against the provider's current docs: how a shared mailbox is granted, and whether its sign-in accepts the office Mac's name as a return address. Neither is confirmed.
- [x] PD-6.1 **Done 2026-12-03 as part of GL-4 (`mail/graph.py`, `mail/graph_auth.py`, TC-OPS-11); the first run against the client's tenant is OPERATIONS §17 B, at the client visit.** The company's mail provider (Microsoft Graph expected): access to the one shared mailbox (DEC-33), the token in the Keychain, folder delta, attachments.
  Verify against Microsoft's current docs how attachments are fetched with delta (ARCHITECTURE §3).
- [x] PD-6.2 **Done 2026-12-03 as part of GL-4 (`po-dashboard mailbox check`, and `connect-graph` from 2026-12-05, which records the mailbox only after the refusal test passes; TC-OPS-11); run against the client's tenant at the client visit.** A check that the app can read each connected mailbox and is **refused** on any other (RISK-04), and has no
  write permission.
- [-] PD-6.3 **Moved to GL-6 (PD-10.1): real mail in shadow mode, each real document confirmed by the owner (DEC-13).** Re-run the golden set shape on real mail only after the owner confirms each real document (DEC-13).
- [-] PD-6.3a **Superseded by DEC-97: the pilot is reached over Tailscale on the same machine (docs/TAILSCALE.md); an HTTPS proxy and Entra sign-in are GL-7.** Network access (DEC-28, NFR-14), **only once a second factor exists (DEC-34)**: HTTPS with a certificate for the office Mac's name, the app refuses to listen on the network without it, the firewall check, the one-time certificate step on a laptop, and a real sign-in from a second laptop on the real office network (RISK-12). **From the engineering review:** `ssl_certfile` and `ssl_keyfile` passed to Uvicorn from Settings, and Settings refuses a non-loopback host unless `https` and both files are set (the certificate key must be mode 600), so HTTPS cannot be "on" in name only; a per-IP limit on sign-in failures beside the per-account lockout (so one laptop cannot lock a colleague out, or guess across accounts); the `__Host-` prefix on the session cookie; Uvicorn's proxy headers stay off because there is no proxy, so a spoofed `X-Forwarded-For` is never trusted; a real-laptop check that the `.local` name resolves; a startup warning if FileVault is off (`fdesetup status`).
- [-] PD-6.0a **Superseded by DEC-97: the app is a Linux container; the host checks are the profile checks (ARCHITECTURE §18.3), the reader's self-check and the support bundle's disk and sandbox lines (§18.12).** (DEC-72, OPEN-32) The production laptop: a start-up host check (memory, disk, model, Tesseract) shown on the health strip; the macOS-only parts (document sandbox, Homebrew paths, launchd, FileVault check, `setup.sh`) behind small interfaces; a move onto a different machine rehearsed from a backup. Written for another operating system only if OPEN-32 says so. A laptop sleeps, so sleep and lid settings and catching up after waking are checked in PD-6.4.
- [-] PD-6.4 **Superseded by DEC-97: the containers restart themselves (`restart: unless-stopped`) and a Windows scheduled task keeps WSL up (`deploy/windows/`, GL-5; its first run waits for the client visit).** launchd service, restart on failure, start at login (DEC-12); stay-awake settings; what really happens after a power cut, and the Keychain prompt (RISK-10, RISK-11).
- [~] PD-6.5 **Nightly encrypted restic backups, 35 daily copies, pruning, the banner for a missing one, and restore from a restic copy are built (GL-4, 2026-12-03, TC-OPS-15). Still to do: the second copy on an external drive, and the restore drill on the client's PC.** Backups with a tested restore, 35-day pruning; migrations preceded by a backup (§11). **Pulled forward 2026-11-11, because stored originals exist from PD-3.2:** `po-dashboard backup` and `restore`, a safety copy before an upgrade, a refusal of a newer database, 20 tests that restore a backup and compare it (TC-OPS-01). Still to do here: the nightly schedule, a second copy on another disk, 35-day pruning only with the owner's yes, the runbook tested by following it.
- [ ] PD-6.6 **Carried into GL-5 (on hold until the client visit).** 24-hour soak test with a restart in the middle (T-6).
- [ ] PD-6.7 **Carried into GL-5: the runbook is written (OPERATIONS §2 to §18); following it for real is the client visit.** `OPERATIONS.md` filled with the real commands and tested by following it.
- [x] PD-6.8 **Done 2026-12-03 as part of GL-4: the app signs in as itself with a certificate (ARCHITECTURE §18.5), which settles OPEN-13 (a) and DEC-32 for Microsoft 365.** Provider sign-in as settled by OPEN-13(a) and DEC-32.

**Demo:** the office Mac starts the app at login and scans the real mailbox every 5 minutes. Someone on another laptop
signs in over the office network. It survives a restart, and the health page says so.

## Phase 7: Second machine, audit, release

- [ ] PD-7.0 Documentation pass (DEC-25).
- [ ] PD-7.1 Rehearse the install on a clean machine (or a fresh user account) from Git, following README only
  (NFR-07). Fix every gap.
- [ ] PD-7.2 The human test: the Sign-off tab of the test record (PD-1.13) with every row ready, followed by a person.
- [-] PD-7.3 **Superseded by CI (`.github/workflows/ci.yml`: lock check, ruff, mypy, the whole suite including the golden set, the real-documents guard, the test record, the container checks) and `release.yml`; no separate `release_gate.sh`.** `scripts/release_gate.sh`: suites, golden set against the baseline, a repository scan for secrets and
  real documents.
- [x] PD-7.4 **Done 2026-12-05 (the housekeeping review).** Complete [AUDIT.md](AUDIT.md): every requirement Met, Partly or Not met, with its evidence.
- [ ] PD-7.5 Update BUILD_HISTORY and tag v1.0.

**Demo:** the friend installs from Git, loads the demo mailbox, then connects their own.

## After v1 (not planned yet)

**PO Dashboard 2.0 (DEC-74):** searching the text of emails and attachments (ARCHITECTURE §17.7, parked), so the
assistant can answer what a vendor said in passing; drafts to customers (a question about their PO, a sales invoice
difference). Also: more than one mailbox, with keyword rules for mailboxes that are not purchasing-only (DEC-33), automatic vendor email written by the AI layer, a person confirming only when there is no concrete reason to send (DEC-70, replacing DEC-10's "later"), Windows or Linux service (DEC-12),
a malware scan, auto-accept for very high-confidence documents.

## Phase 8: Customer orders and invoice reconciliation

*The owner's request of 2026-11-12, built before Phase 4 resumes (DEC-56). A separate workflow: customer POs against
QuickBooks sales invoices. Design: ARCHITECTURE §16, DEC-56 to DEC-59, written on Opus. Sonnet for building, Opus for the
PD-8.4 rules review. Synthetic data only until the owner shows a real export (OPEN-22).*

- [x] PD-8.0 Documentation pass (DEC-25), 2026-11-12. The owner's four answers (the export is not known yet; customer POs
  come to the purchasing mailbox; everyone signed in sees it; "possibly unbilled" after 30 days); REQ-CO-01 to 16 and
  T-7; DEC-56 to DEC-59; OPEN-22 to OPEN-25 (the export, tolerances, Customer:Job names, where customers come from, each
  with a working assumption); ARCHITECTURE §16 and RISK-16, RISK-17. The owner gave the go-ahead on this plan, 2026-11-12.
- [x] PD-8.1 The tables (§16.1) in migration 0010, new tables only, and `db/customers.py`; the `setting` table and its
  defaults. **Done 2026-11-12 (TC-CO-01 to 03: 27 tests).** 14 new tables; a database with purchasing records upgrades with every purchasing table definition and row identical, and downgrades cleanly; `customers/config.py` reads the settings (one cent, exact quantities, 30 days, charge names, USD, Customer:Job) with a fallback to the default for a missing or damaged value. A unique "ignoring case" rule is carried by a stored key column, so the database itself refuses the second spelling. No purchasing module imports the customer side (a test).
- [x] PD-8.2 Customers (list, add, edit, QuickBooks names, domains) and customer POs: the intake service (§16.2), the form,
  the CSV and Excel import with its template and preview, revisions with Approve and Reject, and the waiting list for
  unknown customers. **Done 2026-11-12 (TC-CO-04 to 08: 74 tests, and the whole flow checked in real Chrome, 62 of 62).** `customers/` (`keys.py`, `service.py`, `intake.py`, `po_import.py`, `listing.py`) and `pages/customers.py`, `pages/customer_orders.py` with eight templates. Every customer PO goes through one `file_po`: created active (the person filing it approves it), skipped as a copy, the next revision pending, or waiting for a customer; nothing is guessed (an exact name or domain only). The import shows a preview and files all or nothing, holding the file in memory for 15 minutes. A Customer orders link for everyone signed in (DEC-56). The search box (`app.js`, `_picker.html`) now serves customers as well as vendors. Not here: reconciliation status on the list (PD-8.4), which for now shows Open, Closed or Cancelled and any revision waiting.
- [x] PD-8.3 The sales invoice import (§16.3, code in `quickbooks/importers/` and `quickbooks/snapshots/`, DEC-60): mapping profiles with the two presets, the preview with missing fields named, the period, observations (new, same, changed, conflicting), credit memos and charges, the upload history with the file kept, and "map to a customer or create one" for an unknown name. **Done 2026-11-12 (TC-CO-09 to 12: 54 tests, and the upload, mapping, keeping, invoice page, repeat and customer linking checked in real Chrome, 63 of 63).** Reader, snapshots and the `/sales-invoices` screens; synthetic samples in `tests/data/`. Behaviour choices that left room are DEC-61 (Assumed). Still synthetic only: the real export is OPEN-22. Not here: the matching and statuses (PD-8.4); resolving a changed invoice (accepting the new figures) comes with the review actions in PD-8.5.
- [x] PD-8.4 The matching engine and status (§16.4, §16.5, code in `quickbooks/reconciliation/`): order of evidence, tolerances, allocations by rule and by a
  person, the confirmed and preliminary levels, coverage and the 30-day rule, history. The owner's ten scenarios and their
  variants are each a test (T-7). Opus reviews the rules before they are ticked. **Done 2026-11-12 on Opus (TC-CO-13 to 15:
  71 tests; T-7 met for the ten scenarios and their variants).** The engine, the loader and run, a person's decisions; the
  pages re-run it at every change. The rules where DEC-59 left room are DEC-62 (Assumed). No screens yet: PD-8.5 shows
  the statuses, the exception queue and the decision buttons.
- [x] PD-8.5 The screens (§16.6, DEC-63): order list with status, figures, filters and CSV, order page with every action,
  exception queue, the invoice page with its review and placing forms; Chrome cases for each. **Done 2026-11-12 (TC-CO-16:
  automated; TC-CO-17: real Chrome).** `quickbooks/reconciliation/views.py` (reads only), the list, CSV, queue and order page in
  `pages/customer_orders.py`, the invoice page, `resolve` and `place` in `pages/sales_invoices.py`, `intake.set_state`
  (close, cancel, reopen) and `imports.resolve_invoice`. An upload now also keeps each line's item as written, so using its
  figures does not lower-case them.
- [x] PD-8.6 Security and regression: malformed and hostile uploads, the route sweep, an audit row for every action, the
  purchasing tests unchanged and green, the migration on a copy of a populated database. **Done 2026-11-12 (TC-CO-18: 16
  tests; the whole suite and ruff and mypy green).** Nine hostile files are refused by both upload pages; every changing route in
  the three sections is swept for session, token, Origin and no server error, and is either audited or only a preview (a new
  route fails the test until it is listed); each action driven for real leaves its audit row naming the person; a populated
  database upgrades again, goes back and comes forward with purchasing rows identical. No defect found.
- [x] PD-8.7 End to end on synthetic records (customers, POs, two uploads, every scenario), then AUDIT.md, the README,
  BUILD_HISTORY and the completion report. **Done 2026-11-12 (TC-CO-19; the whole suite, ruff and mypy green).** One test
  drives only the screens: a customer, nine POs by file, two uploads on different days, every T-7 scenario, then a person
  settles what waited. It found DEF-017 (the CSV showed 25.000000), fixed. AUDIT.md: REQ-CO-01 to 14 Met, T-7 Met, both on
  synthetic records.
- [ ] PD-8.8 (after Phase 4) Customer POs from email (§16.7): the `customer_purchase_order` type, a new prompt version,
  golden-set cases and a re-score, the customer found by sender domain, Accept through the intake service.

**Demo:** upload a synthetic QuickBooks export; the order list shows matched, partial, over-invoiced, not found and needs
review, each linked to its evidence; a person settles an ambiguous match and the audit trail shows it.

## Demo and real-mail UAT (owner, 2026-11-30, DEC-81)

Goal: a client demo on this Mac by mid-week (Wed 2026-12-02), on the client's real documents, as close to real use as
possible. Throwaway demo data folder from `scripts/real_mail_check.py`, with the test Gmail inbox connected (read-only).

- [x] (1) PD-4.7 closed: prompt v3 met every target (committed 19a13a7); the six real emails were read (11/27).
- [x] (2) Vendors Nexus Electronics and ATP Turbo and POs 8097, 8099, 8100 entered from the PO PDFs (stand-ins, units set
  to EA); documents re-matched: four documents match PO 8097. Backup: scratchpad `po-dashboard-before-load.db`.
- [ ] (3) The client's reply (owner is asking for): the QuickBooks open-PO CSV with 8097/8099/8100, vendor names and
  email domains, the original `.eml` files, what each document should be. Replace the stand-ins with it.
- [ ] (4) UAT script in Chrome on the demo data: sign in, Review each document, Accept, line statuses, a late line,
  a follow-up and its draft (Copy), the Assistant. Each failure is a DEF-nnn with a screenshot.
- [ ] (5) Look at the observations from 11/30 with the owner: the Confirmation PDF has no PO number; PO PDFs raise
  value_not_in_source on quantities (the text glues the part number to the quantity); a shipment line is
  line_unassigned. Fix only what blocks the demo.
- [x] (6) A written demo script and a reset (a fresh data folder from a backup) so it starts clean. **Done 2026-12-02**; the script is laptop-only (`po-dashboard-demo-data/DEMO_SCRIPT.md`, it names the client's data).
- [x] (7) **Forwarded mail (DEC-82, owner 2026-12-01):** (a) `extraction/forwarded.py` reads the From: addresses of a forward;
  (b) the setting `company_domains` (Settings page); (c) the matcher uses the original sender's vendor, and the new note
  flag `forwarded_by_company`; (d) tests and one Chrome check (TC-FWD-01 to 03); (e) the demo data re-matched. **(a) to (e) done 2026-12-01**: 1854 tests, Chrome 76 of 76 (DEF-035, a one-off screenshot timeout, logged and retested); the demo data re-matched: four documents lost sender_not_vendor and show the forward note.
- [x] (8) **Done 2026-12-01/02:** DEC-83 (Gmail reads only unread mail, no start-date check, a Settings switch); Review page
  fixes (stale intro text, wider line table, an accepted document shows its accepted lines as matched, TC-ACC-09);
  DEF-036 fixed by DEC-84 (a shipment already recorded on the PO needs a tick, TC-ACC-10 and 11); the full-flow walk
  (Review, Accept, attach, follow-up draft, Assistant) on a restored copy. Clean demo folder `po-dashboard-demo-data/demo`,
  backup `backup-2026-12-01-clean`.
- [ ] (9) **After the demo (owner, 2026-12-02):** (a) label the company's own PO copies in Unmatched ("Our PO, nothing to do")
  once the client confirms; (b) fold **Load from QuickBooks** and **Import CSV or Excel** into one **Upload POs**
  button (each page already recognises the other's file and hands it over); (c) the model glues a line number onto
  some PDF item codes (`3857-20462`); (d) the Assistant's "Insufficient information" line before its list of open
  lines; (e) consider dropping the Home tab (the logo already goes home) if the top bar stays crowded.
- Not in the demo: the app sending email (OPEN-41), phone (OPEN-40), the cloud.

## Fewer touches (owner, 2026-12-02)

Goal: the app does by itself what a person does by hand in the demo, and a person sees only the exceptions. Work on the
branch `fewer-touches` in a separate worktree (`~/Projects/po-dashboard-fewer-touches`), so `main` stays the demo
version until after the demo. Merge only when the owner says so.

**State, 2026-12-03:** FT-1 to FT-4 and the Assistant fixes DEF-037 and DEF-038 are merged into main (the branch
`fewer-touches` after the owner's look); not pushed. FT-5 and FT-6 are taken up by Phase 10 (DEC-94, DEC-96).

- [x] FT-1 DEC-85: fewer false `value_not_in_source` checks (`$.3000`; codes and quantities glued in PDF text). Tests;
  golden-set check on the stored v3 answers (no model run); count the false checks on the real demo documents before
  and after.
- [x] FT-2 DEC-86: a missing PO number is taken from the email thread (`po_from_thread`). Tests, including a stray
  reference code (DEF-025) and two PO numbers in one thread. **Done 2026-12-02 (branch):** TC-MATCH-07, 7 tests.
- [x] FT-3 DEC-87: the second copy of a shipment in the same email is filed when the first is accepted. Tests and a
  Chrome case. **Done 2026-12-02 (branch):** TC-ACC-12 (Chrome), TC-ACC-13 (tests).
- [x] FT-4 Re-run the demo documents through the new rules on a copy (re-match the stored answers, no model run) and
  report what still needs a person. **Done 2026-12-02:** the Sales Order Confirmation PDF now matches PO 8097 from its
  email (`po_from_thread`), no attach; no `value_not_in_source` tick is left on any demo document; the packing-list
  copy is filed when the body is accepted. Still for a person: the shipment body's `AX-T-4R-B` (OPEN-43), the
  Confirmation PDF's line 2 (the model copied line 3's part number; DEC-80 blocks it), the invoice's total that does
  not add up, and the ATP invoice whose email names two POs. The company's own PO copies stay in Unmatched (task 9a).
- [ ] FT-5 OPEN-43, vendor part numbers: waits for the owner's choice and the client's item list.
- [ ] FT-6 OPEN-42, shadow mode then auto-accept: waits for the owner's go-ahead; Opus design and security review.

## Go-live plan (owner, 2026-12-02; DEC-97 to DEC-102)

Goal: the app in real use, as cheaply as possible for the client while trust builds, without weakening correctness.
Four reviews (ChatGPT three times, Claude once) agreed on the architecture; this is the route they settled on. Two
gates: **pilot go-live** on the client's PC (a person accepts every document), then **production go-live** on a cloud
server in the client's account. Every paid account is the client's (DEC-100). Design and security reviews suit Opus;
the build steps suit Sonnet.

- [x] GL-1 Decisions DEC-97 to DEC-102 and OPEN-47 written 2026-12-02 (owner's answers); the README brought up to date.
  The pilot's design is ARCHITECTURE §18, **approved by the owner 2026-12-02**: one image, with the reader in its own
  no-network container; fail closed; deployment profiles; secrets in read-only files; the Graph connector; the
  Anthropic provider with the approved list and no switch to another model (owner: off until performance calls for
  it); nightly encrypted backups with restic (owner: kept, storage is small); start-up after a restart; Linux CI; the
  closure gap. **Owner, 2026-12-02:** DEC-102's Phase 10 designs and the sender rule move to PD-10.0, because during
  the pilot a person still decides every document. DEC-102 (3) (DEC-87 narrowed) stays in GL-3.
- [ ] GL-2 **Designed 2026-12-05 (SCORING.md §8, on Opus; the owner's go-ahead to run it before the visit). Tasks: GL-2.1 the bake-off script (`evals/bakeoff.py`, `evals/prices.toml`, TC-AI-10): **built and tested 2026-12-05, not yet run against Claude** (Sonnet); GL-2.2 the run with the client's bake-off key; GL-2.3 the choice, by the rule fixed in §8; GL-2.4 only with the owner's go-ahead on DEC-103: routing by difficulty in the app.** Bake-off on the golden set (made-up documents only): the 14b baseline against Claude models; the client pays
  the small credit; the result picks the model tier (DEC-98). Needs the client's account (OPEN-47 (d)).
- [x] GL-3 Code fixes before any pilot (**done 2026-12-03, uncommitted: the reader fails closed (no sandbox, no
  reading, the document waits, the banner says so, TC-OPS-08) and deployment profiles with the approved-provider check
  (TC-OPS-07)**; 2026-12-03 also: the closure gap on the PO page (TC-PO-10) and the provider and reply tokens saved with each reading (migration 0014, TC-OPS-09); the branch `fewer-touches` is merged (2026-12-03, after the owner's look) with DEC-87 narrowed to agreeing lines and quantities (DEF-044) and a vendor's "Sales Order" number no longer read as our PO (DEF-043), so PD-10.2 is done; Chrome 79 of 79; **the Opus security review of the reader, 2026-12-03:** five defects found and fixed (DEF-045 to DEF-049, TC-MAIL-29), and what the Linux reader must carry over written into ARCHITECTURE §18.2. GL-3 is done; the provider's request id, cache tokens and retries come with the Anthropic adapter in GL-4): the fail-closed reader and the Linux sandbox (DEC-101 (1)); deployment profiles
  (DEC-101 (2)); the gap shown on a closed line billed beyond shipped (DEC-99); model, provider and token logging
  (DEC-98 (4)); the branch `fewer-touches` with DEC-87 narrowed and its extra tests (DEC-102 (3), PD-10.2). Opus review
  of the sandbox.
- [x] GL-4 Portability: the container (one app process); secrets off the Keychain; the Microsoft Graph connector on
  `MailSource`, limited to one mailbox, with the refusal test (DEC-101 (4); was PD-6.1, 6.2, 6.8); the provider adapter
  in the gateway with the approved-provider list; automated encrypted backups (PD-6.5); Linux CI.
  **Progress 2026-12-03:** secrets as read-only files (TC-OPS-10) done; the Graph connector `GraphSource`, its MSAL
  certificate sign-in and `po-dashboard mailbox check --mailbox A --other B` (the refusal test) are built and tested
  against a pretend Graph (TC-OPS-11); not yet tried against a real Microsoft 365 tenant (needs the client's app
  registration and Exchange access policy, OPEN-47). The Anthropic adapter in the gateway, with the per-call record
  (migration 0015) and the daily token ceiling, is built and tested against a pretend API (TC-OPS-12); no call has gone
  to Anthropic. The app image and its compose file (`Dockerfile`, `deploy/compose.yaml`) build and pass
  `scripts/container_check.sh` (TC-OPS-13). The reader container (§18.2) is built and passes the same script (TC-OPS-14);
  running it found and fixed DEF-050 to DEF-052. Nightly encrypted backups with restic (PD-6.5) are built and pass
  the real restic in the real image (TC-OPS-15). Linux CI (a `linux` job beside the macOS one) runs the whole suite
  in the image's test stage against the reader container, with Actions pinned by commit (TC-OPS-16). **Done
  2026-12-04:** the first Linux run on GitHub is green (both jobs, commit 9b10dd1, run 47231195813), and stays green
  after the 2026-12-04 dependency clean-up (Pillow 13.0.0, reportlab 5.1.2, xlsxwriter 3.3.5, fastapi 0.165.1, ruff
  0.17.6; the 30 golden-set PDFs regenerated, identical in text, positions and pixels; Actions at checkout v7.0.1 and
  setup-uv v10.4.0). The tagged-image push is built (`.github/workflows/release.yml`, `scripts/release_image.sh`,
  TC-OPS-17): it runs on a `vN.N.N` tag only, on a commit that is on main with both CI jobs green, and has been tried
  against a local registry; its first real run is the first tag (GL-5). The reader's security review on Opus moves to
  GL-5, with that step's review.
- [ ] GL-5 **Pilot go-live** on the client's PC. **Started 2026-12-04: the checklist is written (OPERATIONS §17, parts A to
  G; A1 to A5, the client's approvals, ticked on the owner's word).** **First (owner, 2026-12-02): a pre-deployment checklist written in
  OPERATIONS and walked through item by item with the owner; nothing is installed until every item is checked.** The
  must-haves: the client's written OK (including Claude reading documents), the reader refusing to run without its
  sandbox, mail access limited to one mailbox, no public access, WSL unable to see the C: drive, backups with one
  restore test, start after a Windows restart. Then: WSL2, the container, Tailscale with the client's Microsoft sign-in,
  backups to their OneDrive and a drive with one restore drill, a 24-hour soak with a restart (was PD-6.6), the
  OPERATIONS runbook followed for real (was PD-6.7), a security review on Opus. Gate: OPEN-47 done.
  **Security review on Opus done 2026-12-11** (reader and pilot set-up; OPERATIONS 17 item 8): fixes in the same
  branch (C6 and C4 on the Windows side, the release waits for all four checks, digests, DEF-058; TC-OPS-22). Next:
  the refreshed engineering review, then the tag `v0.1.0`.
- [ ] GL-6 Phase 10 on the pilot (PD-10.1 to PD-10.8), with real mail in shadow mode.
- [ ] GL-7 **Production go-live** on a client-owned cloud server when the client asks: Entra MFA, an HTTPS proxy, rate
  limits, monitoring, separate-account backups, a private deploy repository, incident and continuity notes, the
  client agreement, a security review on Opus; Phase 10's core scored on real mail.
- [ ] GL-8 Automatic acceptance, kind by kind, as each passes its gate (DEC-96, PD-10.9).

## Pilot build (owner, 2026-12-28): the client asked for the pilot on their PC now

*Proposed 2026-12-28, on Sonnet; waits for the owner's go-ahead. Track B (the cloud package) was paused until the pilot was running; **the owner restarted it on 2026-12-31** (DEC-116).*

**The owner's answers, 2026-12-28.** (1) The AI is Claude, a Sonnet-class model pinned by name, with no routing (GL-2.4 stays off); the bake-off is not a gate for
the pilot, and the client enters their own key at the PC (A2 and A4 are ticked). (2) DEF-067 is fixed before the first tag. (3) Mail comes from the
Microsoft 365 mailbox (Graph); the client's administrator must have done `docs/ADMIN_STEPS.md` first (B1 to B3 are open). (4) The PC is back online
and the visit is this week.

**What "the build" is.** The pilot is the tag `v0.1.0` on `main`: one image, built by the release workflow after all four checks pass, pinned by digest in the
install command. The owner installs it with `deploy/install.sh`. Nothing is built that is not already on `main`; this section is the last mile.

- [x] PB.1 **Done 2026-12-28 (TC-OPS-30).** Fix DEF-067: `release_image.sh` builds with `--pull --no-cache`, with a test (TC-OPS-17) and the defect closed.
- [x] PB.2 **Done 2026-12-28 (TC-OPS-30): `claude-sonnet-5-5`, effort `medium`, ceiling 2,000,000 tokens a day, written into OPERATIONS 17 and tested against the install notes.** Pin the model for the pilot: the Sonnet-class name in the pilot profile, the approved-provider list naming only Anthropic, the daily token
  ceiling set; a test that the pilot profile starts with exactly that, and that a made-up document reads end to end against a stub (no real key in any test).
- [x] PB.3 **Done 2026-12-28: the refresh is the last section of `docs/ENGINEERING_REVIEW.md`; it still has to be sent to the owner before the tag.** Bring the engineering review (`docs/ENGINEERING_REVIEW.md`) up to date for go-live, as the owner's standing rule asks, and send it before the tag.
- [x] PB.4 **Done 2026-12-28: `install_check.sh` and `pilot_dry_run.sh` both pass; full suite 2217 passed, 2 skipped.** Walk OPERATIONS 17 A to E on the owner's Mac once more with `scripts/pilot_dry_run.sh` and `scripts/install_check.sh`, so the visit holds no surprise that the Mac can show.
- [x] PB.5 **Done 2026-12-28: `v0.1.0` is on `main` at 68ed02c; the release workflow's first real run built the image fresh (DEF-067) and pushed it. Digest: `ghcr.io/pandaspace83/po-dashboard@sha256:0febce2d36b03379e7091c0b9752f8807a0c44845be7a891c0216b106d61e3e9`. Found: a tag pushed straight after a merge is refused, because the four checks run again on `main`'s squash commit; wait for `main`'s CI, then re-run the release. The gate worked as designed.** The first tag: `v0.1.0` on `main` once the four checks pass; the release workflow's first real run (TC-OPS-17); the digest is written into the install
  notes and the printable sheet. **The tag is the owner's to ask for.**
- [x] PB.6 **Changed by the owner, 2026-12-28: no printable sheet. The digest is in OPERATIONS 17, with a who-does-what list for the visit; the owner asks the client for the details on the day.** The visit pack: the printable sheet brought up to date in the order things are done, the install command with the digest, and a short list of what to
  bring (the client's administrator, the certificate, the key, the forwarding test, the backup password's keeper).
- [ ] PB.7 Support the visit: after the visit, record what the PC showed (WSL, the three PowerShell scripts' first run, the restart test, the restore drill) in OPERATIONS 17
  and the test record, fix what it found, and start the 24-hour soak (was PD-6.6).

**Not part of the pilot build:** the bake-off run, the cloud package, auto-response, Phase 10 and automatic acceptance.

## Parallel tracks while the pilot waits (owner, 2026-12-15; DEC-106)

*Proposed 2026-12-15; the owner approved writing it and said the Azure rehearsal may use the owner's own account. Nothing below is built yet.*

**The rule.** The pilot is one image, pinned by digest (the tag `v0.1.0`). After the tag, `main` moves on, and the PC changes
only when someone runs the install again with a new digest. So work for later phases never waits for the client's answers,
and never touches what is installed.
- New work is **off by default** in the pilot profile, and `main` stays releasable. The pilot image never contains code written
  after its tag, so it cannot contain sending code.
- A fix for the pilot is another tag on `main`. The release workflow only releases a commit that is on `main` (ARCHITECTURE
  18.9). A `release/pilot` branch would need that rule changed; decide it if a fix ever has to go out before unfinished work
  is safe on `main`.
- Database changes only add to the pilot's schema; the app already refuses a newer database and makes a safety copy first.
- No real data, no client name and no client key in any track below. Only made-up data goes to any external service (DEC-98).

| Track | Builds now, on made-up data | Waits for the client or the pilot |
|---|---|---|
| **A. The pilot line** | Fixes only, after the security review: DEF-058 done; the PC's first run | The PC itself, the Windows steps, the tag, the soak, real mail |
| **B. The cloud package (GL-7)** | Design, infrastructure template, proxy, sign-in, backups, a rehearsal in the owner's Azure account | The client's account, their decision, real data |
| **C. Auto-response (OPEN-41)** | The design; code only after the owner lifts DEC-07 for sending | The client's comfort, the send permission on their mailbox |
| **D. Phase 10 and the loops** | PD-10.0 design, the code, scoring on the golden set | The measured gate on real mail (DEC-96), automatic acceptance (GL-8) |

**Track B: the cloud package (what the client sees if they go cloud, and what it costs).**
- [x] PT-B.0 Documentation and design, on Opus (DEC-25). Why Azure (the client is on Microsoft 365: Entra for sign-in with MFA,
  Graph for mail, one bill) against a cheaper host; a monthly cost for each, with the prices checked on the day; the security
  design (network, secrets in the platform's secret store, backups into a separate account, who may reach the server). The
  one-page comparison with the pilot PC for the client's decision (the owner supplies the client's own cost figures: this is the
  ROI the client asked to see). Asks the owner every OPEN question this track needs.
  **Written 2026-12-15, on Opus, and approved by the owner the same day:** ARCHITECTURE §19 and DEC-107; OPEN-48 to OPEN-54 put to the owner. The cost
  comparison (prices read that day from Azure's price list and the providers' own pages) and the one-page comparison for
  the client are laptop-only: `real-docs/CLOUD_COSTS_2026-12-15.md` and `real-docs/CLOUD_ROI_2026-12-15.md`. The second
  waits for the client's figures (OPEN-53). Found on the way: Tailscale's free plan does not cover business use, so the
  pilot needs a paid plan (OPEN-54). **The owner, 2026-12-15:** Azure; public with Entra; Contributor for the install only;
  backups in a second subscription; the client told about Tailscale's plan before the visit (OPERATIONS 17 A7). **Timing:**
  the pilot runs on the PC first; after a couple of smooth weeks the client is expected to ask for auto-response, and the
  cloud is proposed then, with its price breakdown. OPEN-50 answered the same day. Still open: OPEN-53, which waits for the cloud proposal.
- [x] PT-B.1 (2026-12-18) An infrastructure-as-code template (Bicep, ARCHITECTURE §19.9) for one small server, a network that
  opens only HTTPS, and a secret store. `deploy/azure/` (main, backup, cloud-init, examples, README); TC-OPS-23, 13 tests on
  the compiled templates; Bicep in the macOS CI job. **Compiles and passes its tests; not deployed.** Found: Contributor
  cannot make role assignments or locks, so someone who is Owner of the group runs the deployment: the client's
  administrator (the owner, 2026-12-18; OPEN-55). PT-B.5's install notes must say so.
- [ ] PT-B.2 Caddy in front of the app and Entra sign-in with MFA checked in the token, plus one local break-glass admin with a
  second factor (ARCHITECTURE 18.3, GL-7). The `production` profile's rules. **Planned 2026-12-18 on Opus; the owner the same
  day: go ahead, OPEN-56 and OPEN-57 as proposed (DEC-109).** Built on made-up accounts; nothing is deployed. All of it works in the
  `production` profile only: `local` and `pilot` sign in as today, and a test holds that, because the pilot's tag is not made yet.

  **What the planning found (it corrects ARCHITECTURE §19.3 in PT-B.2.0):**
  1. MSAL does not check the sign-in token (from 1.38; 1.39.0 is installed, and its source says the app must). The app
     checks it with PyJWT, which MSAL already brings in.
  2. Microsoft documents `amr` as an optional claim for v2.0 sign-in tokens, so the design's MFA check stands. Under
     Security Defaults, though, Microsoft decides when to ask for MFA, so a person can arrive without `mfa` and be
     refused (OPEN-57).
  3. Microsoft says never to authorise by email or user name. The email is used once, to link a person an admin already
     added; after that only `oid` counts. Guest accounts are refused (`acct`).
  4. The session cookie is `SameSite=Strict`, so it is not sent on the way back from Microsoft. The callback answers with
     a page that moves on by itself, as the mailbox connection does.
  5. A public password page would let anyone lock the emergency account or make the server compute argon2 hashes (OPEN-56).
  6. Caddy 2.11.9 (2026-11-05) is older than Go's fixes of 2026-12-08, and some of those are in the web-server code a proxy
     runs. restic's reason for accepting them does not hold here.
  7. Azure's free web name is not on the Public Suffix List, so Let's Encrypt may count it with every other `azure.com`
     name. A name under the client's own domain avoids that (OPEN-53 (g)).

  - [x] PT-B.2.0 (2026-12-18) Docs first (DEC-25): §19.3, §19.4 and the §18.3 table corrected, DEC-109, the test cases listed in §19.3.
  - [x] PT-B.2.1 (2026-12-18, `auth/entra.py`, TC-SEC-10; not yet used by any page) **The token check,** a module with no web code. Only RS256, with keys from the client's tenant address; issuer,
    audience, tenant, nonce and times; `amr` has `mfa`; `acct` is 0; `oid` present. One test for each way to be refused.
  - [x] PT-B.2.2 (2026-12-18; TC-SEC-11 to 13; not yet seen in a browser, that is PT-B.2.6) **Sign-in with Microsoft:** start and callback routes (code flow, PKCE, the app's certificate). The state travels
    in a short-lived encrypted cookie, so strangers cannot fill the server's memory. The return address comes from the
    settings, never from the request. People are added with no password and linked at first sign-in. Migration 0016 only
    adds columns. Password sign-in, resets and temporary passwords are off. The tenant id must be a real id, not `common`.
  - [x] PT-B.2.3 (2026-12-18, TC-SEC-14; not yet seen in a browser; PT-B.5's install must also let the support user run
    `support.sh break-glass-open` and `break-glass-close`) **The break-glass admin** (OPEN-56): one account, a password and a 6-digit code, each code accepted once. The
    code's secret is in the Key Vault and the password's hash in the database, so neither place holds both. No recovery
    codes: a lost phone means a new secret in the vault. Using it is audited and raises a banner.
  - [x] PT-B.2.4 **Caddy** (done 2026-12-18; TC-OPS-24; DEC-110; releasing its image is PT-B.5): a third container in a production compose file, pinned by digest, with a read-only root and as few rights as
    it can run with. Port 443 only, its admin interface off, size and time limits, and no access log (the address of a callback
    holds a code). No rate-limit plugin: the app limits its own sign-in routes. The image joins the weekly scan; if no release
    has the Go fixes, it is built from source with a fixed Go. Its certificate key sits on the data disk: an exception to §19.4, written down.
  - [x] PT-B.2.5 (done 2026-12-19; TC-OPS-25; not tried against a real tenant) **The app registration,** as a file and steps for the client's administrator: one tenant, one return address, `openid profile
    email` only, the `amr` and `acct` claims, and only assigned people may sign in. A test reads the file.
  - [x] PT-B.2.6 (done 2026-12-19; TC-SIGN-12 to 15; DEF-061 and 062 found) **Proof:** the app behind the real Caddy on the Mac, with a pretend Microsoft, in Chrome: sign-in, each refusal in plain words,
    break-glass, sign-out, and a forged address header not believed. Then a security review on Opus. **Not provable before
    PT-B.4:** that real Entra tokens carry the claims, and a real certificate. Those are the rehearsal's first two checks.
  - [x] **The security review, on Opus** (done 2026-12-19): no way found to sign in without being entitled to. Four findings, all fixed: DEF-063 (Microsoft
    not answering stopped the whole app), DEF-064 (Caddy could reach the Key Vault; TC-OPS-26), DEF-065 (an error's own words in the container's log, in the
    pilot too) and DEF-066 (a stranger could block sign-ins). What remains of DEF-066 is in ARCHITECTURE §19.3.

  **Known limits:** someone removed in Entra keeps an open session for up to 30 idle minutes, 12 hours at most, unless an admin
  disables them in People. Sign-out ends the app's session, not Microsoft's. **Models:** PT-B.2.0 and the review on Opus, the build on Sonnet.
- [ ] PT-B.3 Backups to the separate account, and monitoring that reaches the owner (ARCHITECTURE §19.5, §19.8; DEC-111
  proposed). **Planned 2026-12-21 on Opus. The owner answered OPEN-58 to 61 the same day: the app's
  user may reach the metadata service, the same region with a subnet rule, restic built from source, the missed-backup alert
  only. The owner gave the go-ahead the same day.** Built and proved on made-up
  data on the Mac and in CI. Azure itself is PT-B.4's proof. (Rate limits were settled in PT-B.2: none at the proxy, DEC-109.)

  **What the planning found:**
  1. Azure ignores storage address rules for requests from the same region (Microsoft's page, read 2026-12-21). PT-B.1's backup
     firewall lets in only the server's address, so it would refuse the server in the same region. The owner chose the same region,
     so the server's subnet is let in instead (OPEN-59). Nothing is deployed, so nothing is broken.
  2. restic 0.20 signs in as the VM's identity by itself (Microsoft's own library: no key, no SAS), so shared keys stay off.
     But since DEF-064 only root reaches the metadata service (OPEN-58).
  3. The server's role may delete the container as well as current blobs. Container soft delete keeps it for 35 days, and the
     role cannot delete versions or soft-deleted copies (Microsoft's role definition, read 2026-12-21).
  4. Bringing back a wiped restic repository blob by blob means thousands of files. Point-in-time restore does it in one
     operation, and needs change feed, which the template does not turn on yet.
  5. A metric alert cannot say "nothing was written": Azure sends no metric when nothing happens. A log search alert can (OPEN-61).
  6. Three of restic's seven accepted Go advisories are in code it would now use as a client (OPEN-60). No newer restic exists.

  - [x] PT-B.3.0 (2026-12-21) Docs first (DEC-25): §19.5 and §19.8 rewritten, DEC-111, OPEN-58 to 61, the test cases (§19.5).
  - [x] PT-B.3.1 (done 2026-12-21; TC-SEC-08, TC-OPS-26; DEF-067 found) restic and the fence (OPEN-60, OPEN-58): restic built in the image's restic stage, its source and Go pinned;
    the advisories it removes taken out of `osv-scanner.toml`; the fence lets the app's user reach the metadata service; `fence_check.sh`
    updated (TC-SEC-08, TC-OPS-26).
  - [x] PT-B.3.2 The app backs up to Azure: `azure:` accepted in production only, `PO_DASHBOARD_BACKUP_ACCOUNT`, restic's
    environment (the account name, the VM's identity only), the repository's existence asked of restic, the cache on the
    data disk, a thirtieth of the data read back each night, restore and `backup-now` from `azure:`. Proved in a container:
    restic signs in through a stand-in metadata service, past the fence, and writes to Azurite (TC-OPS-27).
    **Built 2026-12-22** (ARCHITECTURE §19.5): `scripts/azure_backup_check.sh`, in CI's Linux job. Found on the way and
    fixed: the nightly trim never trimmed (DEF-068), on the pilot too.
  - [x] PT-B.3.3 (built 2026-12-23, TC-OPS-28; ARCHITECTURE §19.5) The templates (OPEN-59, OPEN-61): a `Microsoft.Storage` service endpoint on the server's subnet and its id as
    an output of `main.bicep`; in `backup.bicep` that subnet let in, the address list empty by default, change feed,
    point-in-time restore for 34 days, the change alerts in the backup subscription, the storage log and the missed-backup
    alert. Tests on the compiled templates (TC-OPS-28). The shared-key parameter was removed (the account is written with it off).
    Nothing is deployed: Azure accepting the cross-subscription subnet rule, point-in-time restore and the alert firing are PT-B.4's.
  - [x] PT-B.3.4 (built 2026-12-26, TC-OPS-29; OPERATIONS §20) The runbook (OPERATIONS): what each alert means and what to do; restoring onto a rebuilt server (its new
    identity needs the role, so `backup.bicep` is deployed again); bringing back a wiped container; the monthly drill.
    Written before anything is deployed: the Azure commands are Microsoft's documented route, and the rehearsal (PT-B.4) walks them. Found
    while writing: a container removed with Delete Container cannot be brought back by point-in-time restore, so the order is
    undelete first, then restore the blobs. Two tests keep the page and the templates in step (every alert is explained; the commands and their order).
  - [x] PT-B.3.5 (done 2026-12-31) A security review on Opus of what PT-B.3 changed: the fence, restic's sign-in, the template's rights. The fence,
    the sign-in and the rights hold. Five findings, all fixed: DEF-077 to DEF-081 (ARCHITECTURE §19.5, DEC-117). The owner agreed the same day: old
    versions are never removed by a rule, and a second alert at $0.50 a month.

  **Proved only at the rehearsal (PT-B.4):** the server's identity writes a backup and cannot delete a version; a wiped
  container comes back by point-in-time restore; a skipped night raises the missed-backup alert; what it all costs.
  **Models:** PT-B.3.0 and 3.5 on Opus, the build on Sonnet.
- [ ] PT-B.4 **A rehearsal in the owner's own Azure account** with made-up data only: no client name, no real mail, no client
  key. Before it starts: a spending limit and a budget alert set by the owner, the resource group named, and the teardown
  written. A spending limit exists only on a credit subscription; pay-as-you-go has budgets that warn only. **The owner,
  2026-12-15 (OPEN-50):** a free account with $200 of credit (spending limit on), then pay-as-you-go; a $25 budget; no AI.
  The credit lasts 30 days from sign-up, so the account is opened when PT-B.1 to PT-B.3 are ready (ARCHITECTURE §19.11). Everything is deleted at the end, and what it cost is written down. The owner opens and pays for the account.
- [ ] PT-B.5 The client-facing package: the install notes for the cloud, the cost page, and the rollback. Ready to hand over
  the day the client says yes. The real deployment is in the client's accounts (DEC-100).

**Track C: auto-response (OPEN-41, DEC-07).**
*Design agreed by the owner 2026-12-31: [AUTO_RESPONSE](AUTO_RESPONSE.md) (DEC-120). Its section 15 is the order of work and replaces PT-C.1 and PT-C.2; it starts after the client has answered.*
- [x] PT-C.0 Design, on Opus: what the app may send and to whom, drafts for a person to approve first or sending by itself,
  which mailbox permission (scoped to the one mailbox, with a refusal test like B2), a daily cap, an off switch, the audit of
  every message with its evidence, the words of each message, and how a wrong send is handled (sent mail cannot be taken back,
  so DEC-89's "reversible" needs its own answer). **No code until the owner lifts DEC-07 for sending only and says so.**
- [ ] PT-C.1 The code, behind a setting that is off in the pilot profile, in its own module, with DEC-07's test changed to
  allow exactly that module and nothing else.
- [ ] PT-C.2 Test cases, a browser case and a security review on Opus before it is ever turned on.

**Track D: Phase 10 and the loops.** PD-10.0 to PD-10.8 as in the Phase 10 section, built and scored on the made-up golden set;
the owner's loop and agent prompts go in at PD-10.0. The ideas from 2026-12-15, to be settled there, not built before:
(1) a developer-side loop on the owner's Mac that runs the checks or reads a failing CI or weekly scan and proposes a fix on a
branch, never on `main`, never merging, stopping after two failed tries without touching git; (2) the existing support watch
(`support-bundle` and `support-judge`) run on a schedule, with a model writing plain words only when the verdict is amber or red;
(3) fixes of data inside the app (re-match, copy or new part), proposed by the model, checked by code, accepted by a person,
reversible and audited (DEC-89). **Not wanted:** a loop that rewrites the app's own code, commits by itself or resets git:
tests passing is not the same as a rule being right (DEF-058), the pilot's code cannot change, and business rules are the
owner's.

**Order.** PT-B.0 and PT-C.0 first (docs, on Opus), then PT-B.1 to PT-B.4 (Sonnet), then PD-10.0. The owner's go-ahead is needed
for each design before its code. Housekeeping: no advisory is accepted any more (restic's went in PT-B.3.1, 2026-12-21; the `orjson`
ones on 2026-12-18). Look by 2027-01-20 for a Caddy release with the newer certificate libraries (DEC-110).

## The open PO report closes finished orders (owner, 2026-12-11; DEC-104)

*Built 2026-12-11; merged in PR #19. Chrome case passed 2026-12-11. DEF-058 (a partly matching report) is open.*

- [x] PD-1.14.0 (2026-12-11) DEC-104; test cases TC-QB-13 and TC-QB-14 written. REQUIREMENTS (REQ-INV-07) and ARCHITECTURE §4 done.
- [x] PD-1.14.1 (2026-12-11) No new close reason and no database change (rebuilding the line table risks the records that
  point at it): the line is stored as received and told apart by its note, "Closed - as per QuickBooks Report, <date>".
- [x] PD-1.14.2 (2026-12-11) On upload of the Open POs report: close open POs and lines that are not on it, except POs dated after
  the report; audit each one with the report's date and the upload date. A PO on the report whose vendor is unknown still counts as listed.
- [x] PD-1.14.3 (2026-12-11) The result page lists what was closed, with a reopen button; the PO page shows
  "Closed - as per QuickBooks Report, <upload date>".
- [x] PD-1.14.5 (2026-12-11) The reminder banner after 30 days (TC-QB-16) and the Shipments and tracking panel on the PO page,
  a link for every tracking number (TC-QB-15); the Review list has a Tracking link column.
- [x] PD-1.14.4 (2026-12-11) The browser case in Chrome: TC-QB-17 (Review link, PO panel, the report closing a PO); the full run passed 80 of 80 after DEF-056 and DEF-057 (test fixes only).

## Learning from email, first release v0.1.2 (owner, 2026-12-31; DEC-115)

Go-ahead given by the owner on 2026-12-31, to be built and tested while the client is away for 4 days. It takes the
first parts of PD-10.3 to PD-10.6 and PD-10.8. Accepting without a person (PD-10.9) is not in it.

- [x] LE-1 (2026-12-31) Claude refuses every document on the pilot PC: find the reason with made-up documents, fix it, add a test, and
  log the defect. Then score Claude on the golden set (GL-2), since no real Claude reading is on record.
  Claude scored on 100 made-up documents (claude-sonnet-5-5, medium, 2026-12-31): nothing invented, no wrong PO or line; T-1 98.0% against a target of 100% (two "thanks, received" emails with no order details had their PO number left blank).
- [x] LE-2 (2026-12-31) Our POs from forwarded and copied mail: the vendor is read from the PO itself; one press creates the PO.
  Sender trust as DEC-92 and DEC-101 (3), with a security review before release.
- [x] LE-3 (2026-12-31) Vendors learned without a person: name, email and postal address from the company's own POs; a known vendor is
  matched despite small spelling differences, and is not saved twice.
  The vendor question was tried on nine made-up POs with the real Claude: nine right.
- [x] LE-4 (2026-12-31) Rules from corrections: a vendor's part number for ours; approved once, listed and removable on the vendor's page.
- [x] LE-5 (2026-12-31) Unmatched documents matched again when a PO, a vendor or a rule arrives.
- [x] LE-6 (2026-12-31) "Accept all clean documents" on Review.
- [x] LE-7 (2026-12-31) The silent record of what the app would have accepted, with a report per kind of document.
- [ ] LE-8 Test cases, Chrome evidence, security review, release v0.1.2; installed when someone is at the client's PC.
  Released 2026-12-31 (digest in OPERATIONS 17). Left: the install, and the retest of DEF-071 there.
- [ ] LE-9 The client's guide (Word and PDF, laptop only): preparing the vendor and PO files, every screen, and test
  scenarios with screenshots on one test PO; the full Open POs report uploaded weekly.
  Written 2026-12-31. Left: the owner's read-through.

## Feedback for future installations (owner, 2026-12-30, from the first install; recorded 2026-12-31)

**Recorded, not planned: nothing here changes v0.1.2.** Each line becomes a task only after the owner's go-ahead.

- **FB-1 Too much work for the administrator.** The steps were clear, but there were too many.
- **FB-2 It must work without an administrator present.** When someone who is not technical (an owner or a CFO) has to do
  the steps, the client's confidence is lost at once.
- **FB-3 An easy, smooth install with few steps.** Two ways. **Chosen 2026-12-31 (owner): (b), for every future client
  (DEC-116).** **Go-ahead given the same day:** PT-B.3.5, then PT-B.4 and PT-B.5.
  - **(a) One script, run once,** that does everything itself, including switching between the Windows accounts. People set
    only the passwords, or the script makes strong, unique ones.
  - **(b) Fully web-based:** nobody at the client installs anything.
- **FB-4 No backups to set up.** The client sees the mailbox as the copy. Find a workaround for the backup folder and the
  backup password the install asks for.
- **FB-5 The app still says Gmail** where it should say Microsoft 365 (DEF-076). **Fixed 2026-12-31 for the next version,**
  together with DEF-072 and the findings of the v0.1.2 security review that need no new behaviour (DEF-082, DEF-083); in v0.1.3.

**Talked through with the owner, question by question, 2026-12-31 (DEC-119).** This is the order of work now:

1. **Finish the pilot** on the client's PC: install v0.1.3 (v0.1.2 was never installed), offer a second copy of the backups on
   OneDrive or a USB drive again, bring the guide and ask what they still have to look up. The automatic start works (DEF-074).
2. **The automatic email response** (Track C), its design first.
3. **The return on investment,** measured from real use.
4. **The client decides about the cloud,** with the cost estimate. Cloud work (PT-B.4, PT-B.5) is stopped until then.

For future clients, not scheduled yet:

- [ ] FB-6 One command for an install on a PC: it builds, chooses its own passwords and sets up the automatic start, the "Log on as a
  batch job" right included. The steps say first that the app needs its own PC or its own Windows account.
- [ ] FB-7 Silent copies every night with no password to type; a second place (OneDrive or USB) if the client agrees. With a
  second place, the password is shown once, because it is needed when the PC is gone.
- [ ] FB-8 The move from the PC to the cloud with everything in the app, tried before it is offered to anyone.

**Claude's notes for when this is planned (not decisions):**

- (b) answers FB-1 to FB-4 together, and most of it is built: Track B (PT-B.1 to PT-B.3), paused since 2026-12-28. Left are
  PT-B.3.5 (security review), PT-B.4 (rehearsal with made-up data) and PT-B.5 (the package). Someone still sets up and pays for the server.
- With (a) or (b), an administrator of the client's Microsoft 365 must still approve the app's access to the one mailbox. It can be
  made shorter, not removed.
- For (a): a password the script makes must be shown once and kept by the client; DEF-074 and DEF-075 are part of it.
- FB-4: the mailbox does not hold what people did in the app (accepted, corrected, typed, uploaded, accounts). Ideas:
  automatic backups with nothing to type (the server in (b) has them), or an install that runs without backups after the
  client is told, in writing, what a broken PC would lose.

## Phase 10: Email only: the app does the heavy lifting (owner, 2026-12-02)

Goal: everything comes from the mailbox (DEC-88). The app reads each email completely, tells our POs from vendor replies
and customer POs, ties every document of a PO together whatever the order and however it is split, learns from each
correction, and takes on the decisions it has proved it gets right, so a person sees only the exceptions. The rules for
any new AI step are DEC-89: local, checked by code, reversible, visible. Each step is scored on real mail before the
next. Design and scoring work suit Opus; the build steps suit Sonnet.

- [ ] PD-10.0 Documentation and design (DEC-25), on Opus. Decisions DEC-88 to DEC-96 and OPEN-44 to OPEN-46 written
  2026-12-02 (owner agreed). Still to do: ARCHITECTURE sections for complete reading, roles and parties, the order file
  and its loop, learned rules, the resolver agent and the gate, taking in DEC-102 (1), (2), (4) to (6) (evidence by
  cell and column, reading by parts, provisional POs, rule approval, where each fact came from) and DEC-101 (3) (sender
  trust and the approved buyers list), moved here from GL-1 by the owner on 2026-12-02; the owner's prompts for the
  loop, its guardrails and the agent, as input; the scoring design (SCORING.md: what each step is
  measured on, and the gate's targets); where Phase 6 and PD-8.8 fall; the README; the owner's go-ahead.
- [ ] PD-10.1 The scoring set from real mail (OPEN-45, DEC-13): the demo mail first. A baseline of today's code on it:
  per document, what a person had to do. DEF-039 to DEF-042 become cases.
- [x] PD-10.2 Merge the branch `fewer-touches` (DEC-85 to DEC-87, DEF-037, DEF-038) after the owner's look: they are
  the first pieces of this phase. Before merging (GL-3): DEC-87 narrowed to agreeing lines and quantities (DEC-102 (3)),
  and tests for a vendor "Order" number equal to one of our PO numbers, several orders in one thread, quoted old orders,
  and attachments for different POs in one email.
- [ ] PD-10.3 Complete reading (DEC-90): forwarded headers at any depth (To, Cc, Date, Subject), emails attached as
  files, thread headers; copies found before the model, their earlier reading reused.
- [ ] PD-10.4 Roles and parties (DEC-91) and our POs from forwards (DEC-92): both parties read; code decides the role;
  vendors and customers proposed from email; the sender record from the server's header; the PO's vendor checked
  against the forwarded To. Security review of the trust rule (Opus) before anything is created from it.
- [ ] PD-10.5 The order file and its loop (DEC-93): re-match, copy or new part, line balances with what is still to
  come, the cross checks (billed over shipped, the printed total, the quantity that makes the total add up), gaps,
  provisional POs.
- [ ] PD-10.6 Learned rules (DEC-94): recorded from corrections as patterns, applied with a note, listed and removable
  on the vendor's page. DEF-039 and DEF-040 are the first cases.
- [ ] PD-10.7 The resolver agent (DEC-95): look-up tools, the proposal format, the code checks, the job queue; scored
  on the hard cases from PD-10.1; an injection test set (DEC-09).
- [ ] PD-10.8 Shadow mode (DEC-96): what the app would have done, recorded next to what the person did; a report per
  kind of decision.
- [ ] PD-10.9 The gate (DEC-96): the security review (Opus), then the first kind that met its target is switched on,
  with the off switch, the daily summary and the sample sent to review.
- The customer side (customer POs and our sales invoices from email, DEC-56 and DEC-88) follows the same steps once
  PD-10.5 works on purchasing; its order is set at PD-10.0.
- Waits on: OPEN-44 (how mail is forwarded), OPEN-45 (real examples), OPEN-46 (the reader), OPEN-33 and OPEN-39
  (where it runs).

## Phase 9: Assistant: questions about the records (approved 2026-11-13)

*The owner's brief of 2026-11-12. Design: ARCHITECTURE §17; DEC-64 to DEC-69; OPEN-26 to OPEN-31. **Go-ahead given by the
owner on 2026-11-13** (after Gmail end to end and drafting, per OPEN-26). Opus for PD-9.0 and the evaluation design in
PD-9.6; Sonnet for PD-9.1 to PD-9.5. Stage 1 is standalone: no page, no route, no live database, and a stub model in
every test.*

- [x] PD-9.0 Documentation pass (DEC-25). **Done 2026-11-13:** OPEN-26, 27, 28 and 30 answered (LangGraph with the
  guards; as-proposed access; tens of seconds acceptable, ask before any timed 14b run). DEC-65 Decided; DEC-64, 66 to 69
  Assumed until the owner's review at PD-9.7. REQ-AS-01 to 10 written; README status table updated. The TC-AS cases are
  added to the test record with their tests (the record refuses an automated case with no test): about 11 are
  planned from the PD-9.6 list (numbered from TC-AS-04, since PD-9.1 took 01 to 03). Still open: OPEN-29 (assistant drafts beyond fixed templates) and OPEN-31 (vendor
  performance) wait for Stage 2; the office Mac's memory (OPEN-28, OPEN-32) for any second model.

**Stage 1: the foundation, standalone.**

- [x] PD-9.1 Contracts and the read interface (§17.3): `assistant/contracts.py`, and `assistant/backend.py` with the
  synthetic adapter and its made-up fixtures in `tests/data/assistant/` (DEC-13). Adds `langgraph` if OPEN-27 says so.
  **Done 2026-11-13:** the contracts for the turn, rewriting, classification, the workflows, the answer and the trace,
  with the model's two reply shapes kept apart (they cannot carry a confidence, reasons or sources). The read interface
  has six methods (as of, a PO's status, open items, customer orders, exceptions, uploads) and the synthetic adapter
  answers them from `tests/data/assistant/records.json`, comparing keys the way the app does and refusing a fixture the
  live code could never produce. `langgraph` 1.2.21 and `pydantic` added (about 18 MB with what they bring; not imported
  yet). TC-AS-01 to 03, 31 tests; PD-9.6's cases are numbered from TC-AS-09.
- [x] PD-9.2 The gateway, done with PD-4.1: `models/llm.chat_json` for any schema, the one-call-at-a-time lock with
  questions first (DEC-68), seconds and token counts kept; the test that only `models/llm.py` reaches the model server
  covers the assistant. **Done 2026-11-13 (TC-AS-04):** `chat_json` (temperature 0, any JSON schema, a dict back for the
  caller's contract to check) and one lock (`llm.gate`) that `extract` and `chat_json` both take: a waiting question
  goes ahead of every waiting document, questions in order, a running call never interrupted, a fourth waiting question
  gets `ModelBusy`. Both calls now keep Ollama's reply token count beside the prompt count. No change to the extractor.
- [x] PD-9.3 Classification (DEC-66): the rules, the model step, the identifier check, and
  `assistant/prompts/intent_classification.md` (versioned).
  **Done 2026-11-13 (TC-AS-05):** `assistant/classify.py`, `prompting.py` (versioned prompt files, the fence, a flat
  schema for the server) and `prompts/intent_classification.md` v1. The rules split the question into sentences (parts)
  and decide a change word in command position (UNSUPPORTED), a summary word (SUMMARIZE), a draft word with a record
  (DRAFT), or a record with or without a question word (ASK); anything else asks the model, one call per undecided
  sentence. Vendor and customer names are read only by the model, then checked against the words. Rough edges to look
  at in PD-9.7: "which POs are closed?" has no identifier, so it costs a model call; "and close to late" counts as a
  change word (a safe refusal).
- [x] PD-9.4 Rewriting (DEC-67): the reference check, substitution, the model step and its checks, and
  `assistant/prompts/query_rewriting.md`.
  **Done 2026-11-13 (TC-AS-06):** `assistant/rewrite.py` and `prompts/query_rewriting.md` v1. Code puts in the one record
  of the right kind (a PO line counts as its PO); two or more is CLARIFY; the model is asked only for a leaning word code
  cannot place ("what about the invoice?") and only when the question names no record of its own. Its rewrite must add
  no identifier, date or figure and keep the question's identifiers, dates, filters and side, and ask for no change.
  Not checked, for PD-9.7: a vendor or customer name the model adds that the records do not hold.
- [x] PD-9.5 The graph (DEC-64, DEC-65): reference check, rewrite, classify, route, read (synthetic adapter), evidence
  check, then a template answer with sources or "insufficient information"; the tracing guard;
  `po-dashboard assistant ask "<question>" --synthetic`.
  **Done 2026-11-13 (TC-AS-07, TC-AS-08):** `assistant/graph.py` (a LangGraph `StateGraph` with the in-memory saver; its
  state holds only JSON values, because the saver warned about our own types), `workflows.py` (the read step: findings
  from the six read functions, the fixed draft templates of `ledger/drafts`), `answers.py` (the evidence check and the
  words) and `guards.py` (refuses the five tracing variables). A part is read, refused in words, or asked back; a
  question back stops everything else; a DRAFT after an ASK uses that ASK's records; admin-only words (audit trail,
  people list, mailbox) are refused for a buyer. A busy or stopped model has its own answer (`AnswerKind.UNAVAILABLE`
  is new) and rule-decided questions need no model. Tried against the real 14b model: 10 to 20 seconds a call, and
  none for a question that names a record. Gaps for PD-9.6 and PD-9.7: a customer's or vendor's name is read only by the
  model, so "CP-2002 for Northwind" lists both customers; a date is noted but does not narrow; a draft after an ASK
  costs a model call for its own sentence; no drafts to customers and no quantity drafts (the confirmed quantity is in
  a document the assistant cannot read yet).
- [x] PD-9.6 Tests and the evaluation set. **Done 2026-11-13 (TC-AS-09, TC-AS-10).** Timed run on the 14b model (owner's
  yes, OPEN-28): 87 of 89 as expected, 4 min 10 s for the 89 questions (only the 14 that need the model call it; a call
  took 10 to 45 s, the first after loading the longest). The two misses: "Draft a note to Acme Fasteners." came back as a
  question ("which PO, vendor or customer?") because the model did not return the vendor name, so vendor names the rules
  cannot see are the weak point (PD-9.7); and "Hello" was refused as outside the records where the set expects a
  question back (either is acceptable). `evals/assistant/questions.json` holds 89 questions in 13 categories with
  what each answer must be; `evals/assistant/score.py` scores them (stub model by default, `--real` for the 14b).
  All 89 pass. Writing the set found one bug, fixed: "summarize the preliminary alerts" read open POs instead of the
  exceptions. It also settled a rule: "PO 1005" is not "PO-1005" and is reported as not in the records (DEC-57, DEC-09).
  Guards in `tests/test_assistant_eval.py`: the package imports nothing that writes, sends mail or reaches out; the
  read interface has no write or SQL method; a full run attempts no connection. The earlier line follows. With a stub model, each case in the brief: a direct question, a summary, a
  draft, an ambiguous question, a compound question, unrelated history, identifiers kept exactly, no needless rewrite,
  missing and conflicting evidence, instructions planted in a question and in a record, a buyer asking for admin-only
  data, no write reaching the database, no mail code, no outside connection. About 80 synthetic questions with their
  expected result in `evals/assistant/`, and a scoring script. One timed run on the 14b model, only with the owner's yes
  (OPEN-28).

- [x] PD-9.7 Design review with the owner (Opus). **Done 2026-11-13.** Stage 1 shown working (87 of 89 on the 14b).
  The owner's answers: DEC-64 and DEC-66 to DEC-69 Decided, with two additions: code also finds a vendor or customer
  name on record in the question (DEC-66), and a fact from an accepted document links to the email it was accepted from,
  through the stored `source_document_id`, with no model and no search (DEC-69). OPEN-29: fixed templates for the
  assistant too; drafts to customers wait for 2.0. OPEN-31: all five measures, against the first promised date. **Text
  search over email is PO Dashboard 2.0** (DEC-74): of five realistic questions only one needs it, and it would answer
  from unreviewed text with models of 0.3 to 1.2 GB beside the 14b. **Order changed:** PD-4.9, Phase 5 and PD-4.7 come
  before Stage 2, because the assistant reads what they produce.

**Stage 2: the assistant on live records (§17.6, §17.8). After Phase 5 (DEC-74); built before PD-4.7, with its 14b runs
overnight (owner, 2026-11-16). No text search. Design: DEC-77.**

- [x] PD-9.8.0 Documentation pass (DEC-25): the vendor-performance period and where it shows besides the assistant
  (OPEN-31); the page's design; Phase 5's alerts read in place of the open-items flags; the test cases.
  **Done 2026-11-16.** The owner: Stage 2's code now, the 14b overnight when the Mac is idle (DEC-74 changed; PD-4.7
  straight after Stage 2); vendor performance over all time, shown on each vendor's page (OPEN-31). Phase 5 committed
  first (10e38b1). Design in DEC-77: names on record found by code, the five measures counted, the live adapter on its
  own `query_only` engine, alerts from the Phase 5 queue, email-wording questions answered with links, the quantity and
  invoice-difference drafts, the page and its audit row. Test cases are added with each task's tests (TC-AS-11 on).
- [x] PD-9.8 Names on record found by code (DEC-66): a read method for the vendor and customer names, an exact match
  (`name_key`) in the question's words, the model still asked only when the rules cannot decide; the evaluation set
  re-run (the Acme Fasteners miss).
  **Done 2026-11-16 (TC-AS-11), on the stub model; re-run on the 14b 2026-11-20 with PD-9.13's timed run: the Acme
  Fasteners miss is gone (names 4 of 4, decided by the rules).** `RecordsBackend.names()`;
  `classify.find_identifiers` finds a whole name on record, the longer winning across vendors and customers (a bug the
  first test run found: the customer "Acme" was taken inside the vendor "Acme Fasteners"). Q011, Q012 and Q034 now need
  no model call; four new cases (Q090 to Q093), 93 of 93 on the stub.
- [x] PD-9.9 Vendor performance (OPEN-31): `ledger/performance.py`, plain code tested like the status engine; the
  assistant reports it and never works it out.
  **Done 2026-11-16 (TC-AS-12).** The five measures over all time, counted as DEC-77 (2), with a hand-worked ledger in
  the tests (`tests/ledger_world.py` writes rows with fixed dates). A Performance section on each vendor's page; the
  read method `vendor_performance`, whose row gives the page's own words; "how is Acme Fasteners doing?", "is Fabrikam
  Electric reliable?" and "summarize vendor performance" are answered with no model call (Q094 to Q097, 97 of 97).
- [x] PD-9.10 The live adapter: `RecordsBackend` over the functions in §17.1 on a connection with `PRAGMA query_only =
  ON`, a test that a write fails in SQLite itself, the synthetic adapter's contract tests run against it, Phase 5's
  alerts, and the email link for each accepted acknowledgement, shipment and invoice (DEC-69).
  **Done 2026-11-16 (TC-AS-13).** `assistant/live.py`: `LiveBackend` on its own engine, every connection
  `query_only`; five kinds of write and an ORM write fail in SQLite itself, and the app's engine still writes. The
  read method `alerts` (the Phase 5 queue; titles moved to `db/alerts.py` so the assistant never imports the module
  that acts on alerts); a PO carries its accepted entries with their email links (`SourceKind.EMAIL`, kept out of
  the next question's context) and the vendor's confirmed quantity and contact. "Alerts" and "follow-ups" read the
  queue; "what did the vendor say" gets the email links and "not available yet" (Q098 to Q104, 104 of 104).
  `po-dashboard assistant ask --live`. Found and fixed: the Stage 1 contract wanted a customer PO revision of 1 or
  more, but the app files an order as revision 0, so the live adapter would have failed on every original order.
  Noted for the owner: a line shipped in full but not yet invoiced stays late under DEC-75 (8), so its drafted note
  says the goods have not arrived.
- [x] PD-9.11 Drafts on live records: the PD-5.3 templates with the confirmed quantity (so quantity queries work), and
  a new fixed template for a vendor invoice difference (OPEN-29 (a)).
  **Done 2026-11-16 (TC-AS-14).** Each line carries the vendor's confirmed quantity and the PO its contact's name, so
  the quantity query is drafted and the greeting is "Hello Sam,". `ledger/drafts.invoice_differences` (the PO page's
  two invoice checks, tested to agree with `line_warnings`) and `invoice_drafts`, one per invoice that differs. A
  draft naming an invoice gets that template first (Q105 to Q107; Q030 now drafts the quantity query; 107 of 107).
- [x] PD-9.12 The `/assistant` page (§17.8): behind the sign-in gate, a form post with the security token, HTMX, sources
  and email links as links, one audit row per question (OPEN-30); Chrome evidence (`@case`) and an accessibility check.
  **Done 2026-11-16 (TC-AS-15, TC-AS-16; DEF-028 found and fixed).** `pages/assistant.py`, `assistant.html` and its
  answer card: each part's findings by level, what is missing, in conflict or not covered, a draft in an editable box
  with Copy, and the sources as links (the PO, the vendor, the customer PO, the upload, the email). HTMX puts the answer
  on top; without HTMX the post is answered with a redirect. The last 10 answers and their records are kept in memory
  for the sign-in; each question's LangGraph thread is deleted once answered (`Assistant.forget`). One `assistant.ask`
  audit row per question, without its words. "Assistant" is in everyone's top bar; People moved into the admin's
  account menu to keep the bar on one row (DEF-028). Admin-only words are now decided by the rules, so that refusal
  never waits for the model (Q049, Q078). The Chrome run gives the assistant a stub model that is never reached.
- [x] PD-9.13 Security review on Opus before the page is used: planted instructions through accepted records, roles,
  no write path, no outside connection; one timed run on the 14b, only with the owner's yes.
  **Review done 2026-11-16 (ARCHITECTURE §17.9; DEF-029 found and fixed):** a conversation was kept under the sign-in's
  row number, which SQLite gives again to the next sign-in after a sign-out, so the next person could have seen the last
  person's answers; it is now kept under a digest of the sign-in's own token and dropped at sign-out. **Timed run on the
  14b done 2026-11-20 (owner's yes, 2026-11-16),** overnight when the Mac was idle, on commit e2c38f5: 106 of 107 as
  expected; 2 min 36 s for the 107 questions by the scorer's clock (PD-9.6: 4 min 10 s for 89). Only 10 questions
  called the model, once each, 155 s in all, the slowest 38 s; the other 97 were decided by the rules. The one miss is
  PD-9.6's: "Hello" was refused as outside the records where the set expects a question back, which PD-9.6 accepted
  either way. The whole job took 14 minutes; about 11 of them came before the scorer's clock starts, and the log does
  not show what they were. The report is `evals/reports/assistant-14b-2026-11-20.log` (git-ignored).
- [x] PD-9.14 Greetings decided by the rules (owner, 2026-11-23, after PD-9.13's run): a question made only of greetings
  or thanks is asked what it needs with no model call, so "Hello" no longer loads the 14b.
  **Done 2026-11-23 (TC-AS-17).** `classify.GREETING` matches a whole sentence of hello, hi, hey, good morning, thanks,
  thank you, OK, how are you and the like. Only greetings: one CLARIFY part, reason `greeting`, "What would you like to
  know? Ask about a PO, a vendor or a customer, or ask for a draft." A greeting sentence beside a real question is
  dropped before the parts are counted; before this, if the model had made "Hello." a question back, the whole answer
  would have been that question and the real one skipped (DEC-66: any CLARIFY part stops the rest). A sentence with
  anything more in it ("Hi, why is PO-1005 late?") goes through the rules as before. Q039 now needs no model call; Q108
  and Q109 added; 109 of 109 on the stub. No 14b run needed: no case it answers changed.
- [ ] PD-9.15 Fixed replies for everyday chat (owner's brief, 2026-11-23; DEC-79, ARCHITECTURE §17.10). Planned on Opus;
  the code on Sonnet (the owner approved the replies in §17.10 on 2026-11-24). Runs alongside PD-4.7's v2 run, which it does not
  touch (nothing in `extraction/` or `models/llm.py`).
  - [ ] PD-9.15.1 `assistant/replies.toml` and its loader: the catalog of §17.10, every phrase normalised once at load;
    a test that each phrase reaches its own reply, that no two entries share a phrase, and that no reply names a page
    the app does not have.
  - [ ] PD-9.15.2 The catalog check in `classify.py` in place of `GREETING`, before the reference check: whole-sentence
    matches only; catalog sentences beside a question dropped; all-catalog messages get the last reply; GREETING_AGAIN
    when the conversation's last reply was a greeting. Intent `chat`, reason `catalog`, the reply's id on the part;
    `answers.py` gives its text, with no record read and no model call.
  - [ ] PD-9.15.3 The waiting PO in `pages/assistant.py`: after "Which PO?", a message that is only an identifier
    found on exactly one PO or customer PO asks the waiting question again with it; none or two ask again; anything
    else clears the wait. Start over and Cancel. The empty-message words. The audit row's intent and reply id.
  - [ ] PD-9.15.4 Tests: the brief's tables (basic matching, business routing, context, negatives), normalising
    (case, spaces, punctuation, Unicode, emoji), two sign-ins' waits kept apart, and a spy on the model client showing
    no call for every catalog reply. The evaluation set gets each catalog group and the brief's negative list, each
    with its expected model calls. Test cases TC-AS-18 (the catalog) and TC-AS-19 (the waiting PO), and a browser case
    in `scripts/browser_evidence.py`.
  - [ ] PD-9.15.5 The 14b timed run of the evaluation set, after PD-4.7's v2 run has finished (the model does one thing
    at a time); the docs and the test record.

**Demo (Stage 1):** in Terminal, `po-dashboard assistant ask` classifies and routes the brief's examples against synthetic
records, answers with sources or "insufficient information", refuses "delete all outstanding invoices", and asks "which
PO?" when the question cannot tell.
