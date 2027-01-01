# PO Dashboard: Technical Architecture

2026-11-04 · Shashank Panda · **v0.4, 2026-12-02. Phases 0 to 5, 8 and 9 are built; §18, the go-live design, is
approved and not built yet.** What is built is tracked in [AUDIT.md](AUDIT.md).

PO Dashboard watches the company's purchasing mailbox or mailboxes for vendor replies to purchase orders, extracts what they say with a local model,
lets a person accept it, and tracks every PO line from "sent" to "closed". It was designed to run on one always-on Mac in the office, used from a browser on people's own laptops (DEC-28); from go-live it runs on the client's PC, then on a server in the client's account (DEC-97, §18).
Requirements: [REQUIREMENTS.md](REQUIREMENTS.md). DEC and OPEN IDs: [DECISIONS.md](DECISIONS.md). The build order is
[PLAN.md](PLAN.md). Each choice below is **Decided**, **Assumed** (a default to confirm) or **Open**.

## 1. Design constraints

- **Nothing leaves the office Mac** except the mailbox fetch, provider sign-in if chosen (DEC-32), and encrypted browser
  traffic to laptops on the office network (DEC-01, DEC-28). Extraction, database, files and logs stay on it.
- **The mailbox is read-only** (DEC-07). There is no code path that sends, moves or deletes mail.
- **A person decides** (DEC-08). Extraction proposes; a person accepts. Only accepted facts change a PO.
- **Documents are data** (DEC-09). Fenced in prompts, validated after the model, never trusted.
- **One gateway for the model** (DEC-05). Swapping or re-testing a model touches one module.
- **Nothing is lost.** Every original is kept, every fact points back to its source, every change is in the audit trail.
- **Several people, one login each** (DEC-20), **everyone sees the same company-wide data** (DEC-29), and **installs from
  Git** (DEC-11).
- **Runs unattended** (DEC-12).

## 2. System overview

One app process does the work; Ollama is the only other process. The scanner is a loop inside the app.

```mermaid
flowchart LR
  subgraph Mailbox["Purchasing mailboxes (read-only)"]
    G[Microsoft Graph<br/>expected production]
    M[Gmail<br/>build and demo]
    F[.eml folder<br/>tests, demo]
  end
  subgraph App["PO Dashboard process on the office Mac"]
    S[Scanner loop<br/>every 5 min] --> I[Intake<br/>store originals, dedupe]
    I --> T[Text extraction<br/>PDF, OCR, XLSX, DOCX]
    T --> X[Extractor<br/>prompt + schema]
    X --> V[Validator<br/>match PO, vendor, lines]
    V --> Q[(Review queue)]
    Q -->|person accepts| L[(Ledger: PO lines,<br/>shipments, invoices)]
    L --> R[Rules engine<br/>alerts]
    UI[Web UI<br/>Jinja + HTMX] <--> L
    UI <--> Q
  end
  O[Ollama<br/>qwen2.5:14b-instruct]
  G & M & F --> S
  X <--> O
  App --> D[(SQLite + file store<br/>data folder)]
  B[Browsers on laptops] -->|HTTPS, office network| UI
```

- **Scanner** asks each connected mailbox for what is new since its saved position, then hands each message to intake.
- **Intake** stores the raw message and each attachment unchanged, records a content hash and skips repeats.
- **Text extraction** turns each part into text with page or cell references.
- **Extractor** sends fenced text and a JSON schema to the model through `models/llm.py` and gets structured fields.
- **Validator** is plain code: it checks the fields against the database before anything reaches a person.
- **Review queue** shows the document beside its fields. Accept, edit or reject.
- **Ledger** holds the accepted facts. Line status is computed from them (§5), never typed in.
- **Rules engine** turns ledger state into alerts (§8).

## 3. Technology stack

Current as of 2026-12-07, checked against `pyproject.toml`, the `Dockerfile` and `deploy/`. Sections 1 to 17 were written for
the first design (an office Mac); where they differ from this table or from §18, the table and §18 are right.

**The running app**

| Part | Tool or service | What it does here | Decided in |
|---|---|---|---|
| Language | Python 3.13, dependencies locked with `uv` | The whole app | DEC-02 |
| Web server and pages | FastAPI, Uvicorn, Jinja2 templates, HTMX 2.0.11 (a copy in `static/`, checksum tested), hand-written CSS | Server-rendered pages, no build step, no script from outside | DEC-03, DEC-45 |
| Database | SQLite (WAL mode) through SQLAlchemy 2; Alembic migrations | One database file on the machine, with a safety copy before an upgrade | DEC-02, DEC-04 |
| Stored originals | Plain files named by their hash | Every email and attachment, unchanged | REQ-IN-04 |
| Background work | Loops inside the one app process: mail scan, document reading, alert rules, nightly backup | No separate queue or scheduler service | §11, §18.1 |
| Sign-in | The app's own accounts, `argon2-cffi` password hashes, server-side sessions. The 6-digit second code is designed but paused (DEC-34); on the pilot the second factor is Microsoft's, at the private network | Roles, lockout, audit trail | DEC-26, DEC-34 |
| PDF and scans | `pypdf`; Tesseract OCR (English) with Pillow | Turns documents into text | DEC-51 |
| Spreadsheets and Word | `openpyxl` with `defusedxml`, the `csv` module, `python-docx` | Reads attachments and uploads | DEC-47 |
| AI reading | Claude, through the one gateway (`models/llm.py`) with the `anthropic` library, on the pilot and production; Ollama with `qwen2.5:14b-instruct` on the development Mac | Proposes the facts; code checks them. The Claude model is chosen by the bake-off (SCORING §8) | DEC-05, DEC-98 |
| Assistant | LangGraph and Pydantic | Questions about the records: fixed read functions, rules first | DEC-64 to DEC-69 |
| Mail | Microsoft Graph with `msal` (certificate sign-in, `Mail.Read` through Exchange, one mailbox); the Gmail API and a folder of `.eml` files for testing; `httpx` for the calls | Reads mail; never sends, moves or deletes | DEC-06, DEC-07, DEC-101 (4) |

**Where it runs (the pilot)**

| Part | Tool or service | What it does here | Decided in |
|---|---|---|---|
| Machine | The client's Windows 11 PC with WSL2 (Ubuntu), the C: drive not mounted | Hosts everything | DEC-97, §18.1 |
| Containers | Docker Engine with Compose; image built on `python:3.13-slim-bookworm` (Debian 12) | The app container, and a reader container with no network that opens every document | DEC-101 (1), §18.2 |
| Secrets | Read-only files on the PC (the macOS Keychain through `keyring` on the development Mac) | The AI key, the Microsoft certificate, the backup password | §18.4 |
| Private access | Tailscale (`serve`, never Funnel), signed in with company Microsoft accounts | HTTPS to the app without opening it to the internet | DEC-97, §18.3 |
| Backups | restic 0.20.0 (encrypted) into a OneDrive folder, nightly, 35 daily copies | Recovery of the database and originals | §18.7 |
| Start after restart | `restart: unless-stopped`, systemd, a Windows scheduled task | Comes back by itself | §18.8 |
| Support | A support bundle of counts and fixed words; optional, time-boxed support access with five commands | Looking after the pilot | §18.12 |

**Production later (GL-7):** the same containers on a Linux server in the client's cloud account, with Caddy in front for
HTTPS and Microsoft Entra sign-in. Not built.

**How it is built and checked**

| Part | Tool or service |
|---|---|
| Code and releases | GitHub (public repository), `main` protected; images in GitHub's container registry, released only from a version tag |
| Automated checks | GitHub Actions on macOS and Linux: Ruff, mypy (strict), pytest |
| Security checks | zizmor (workflows), OSV-Scanner (known vulnerabilities), Gitleaks (history), secret scanning, Dependabot |
| Testing | pytest; Playwright in real Chrome with an axe accessibility check; a golden set of made-up documents scored against written targets |

## 4. Data model

Tables, with the fields that matter. Every table has `id`, `created_at`; accepted-fact tables also keep
`source_document_id` and, where known, a page or cell reference.

| Table | Holds |
|---|---|
| `vendor` | name, contact name and email, postal address, `vendor_domain` (many), notes |
| `vendor_part` | vendor_id, the vendor's own part number and our item, each as printed and as compared; state (proposed, approved, declined), document_id (where the correction was made), decided_by, decided_at (DEC-115, §6.5) |
| `purchase_order` | po_number (unique), vendor_id, date_sent, currency, buyer, source (manual, csv, document, quickbooks), created_by; po_date, the PO's own date in QuickBooks from the starting load (DEC-46, migration 0003), never used as the date sent. No status column: status is computed (§5) |
| `po_line` | po_id, line_no, item, description, ordered_qty, unit, unit_price, requested_date; customer, the customer a line is for when QuickBooks names one (DEC-46); closed_reason (received, short, cancelled), closed_at, closed_by and close_note, all empty while the line is open and all required together once it is closed by hand |
| `mailbox` | address (lower case, unique), provider (gmail, graph, folder), location (the folder a folder mailbox reads), connected_by (emptied if that person is removed), connected_at, state (connected, needs_reconnect, disconnected), read_since (only mail from then on is read, DEC-51). Its token or secret is in the Keychain, never here. Built in PD-3.1 (migration 0004) |
| `source_message` | mailbox_id, folder, provider_id, sender, recipients (To and Cc), subject, received_at, message_id_header, raw_path, content_hash (unique: the same bytes are one message, even through another mailbox), size. Built in PD-3.2 (migration 0005) |
| `source_document` | message_id, filename (display only, never a path), kind (body, pdf, image, spreadsheet, word, text, email, other), content_type, stored_path, content_hash, size, state (stored, not_read, read, failed), not_read_reason, text_path, pages. A message's body is a document that points at the raw message. An attachment with bytes already stored is not stored again (unique among non-bodies); a body is per message, because many say only "Thanks". Built in PD-3.2 |
| `extraction` | one model reading of one document (DEC-54, §6.1): document_id, model, prompt_version, schema_version; the queue: state (queued, running, done, failed), attempts, last_error (fixed words), next_attempt_at, started_at, finished_at, seconds, prompt_tokens; what was read: answer (the model's JSON, numbers kept exact), doc_type, po_number as read; matching and review: review_state (waiting, unmatched, no_facts, accepted, rejected, dismissed, superseded), po_id, vendor_id, flags (name, level, line), final (the values accepted, after a person's edits), the entry it created, reviewed_by, reviewed_at, review_note, version (DEC-52). Unique per document, prompt version and model. Lines stay inside `answer` and `final`: the ledger rows an Accept writes are where lines are queried |
| `acknowledgement` / `ack_line` | accepted extraction: po_id, line_id, confirmed_qty, confirmed_price, promised_date, accepted_by, accepted_at |
| `promised_date_history` | line_id, date, source ack, recorded_at: one row per accepted date, so a slip is visible |
| `shipment` / `shipment_line` | carrier, tracking_number, shipped_at, eta; line_id, qty |
| `invoice` / `invoice_line` | invoice_number, invoice_date, total; line_id, qty, price |
| `invoice_charge` | invoice_id, kind (freight, tariff, tax, other), label as printed, amount: charges that are not goods (DEC-48, Phase 4) |
| `shipment_tracking` | shipment_id, tracking_number, carrier: every tracking number of a shipment notice (a notice can list several boxes); `shipment.tracking_number` keeps the first for display (Phase 4) |
| `alert` | rule, po_id, po_line_id (empty for `no_ack`, which is per PO), state (open, contacted, snoozed, dismissed, cleared), basis (the fact it rests on, DEC-75 (9)), quiet_until, first_seen, last_changed, cleared_at. Built in PD-5.1 (migration 0011) |
| `contact_log` | alert_id, user_id, note, contacted_at: "marked contacted" entries |
| `app_user` | email (lower case, unique), password hash, role, sealed TOTP secret, totp_confirmed_at, last_totp_step, failed attempts, locked_until, must_change_password, temp_password_expires_at, disabled_at |
| `session` | user_id, token hash, stage (pending, full), csrf_token (stored in clear on purpose: useless without the session cookie), created_at, last_seen_at, expires_at |
| `recovery_code` | user_id, code hash, used_at |
| `audit_log` | at, user_id (empty for a command-line action or an unknown account), client_address, action, object, before, after |
| `scan_state` | mailbox_id, folder (one row each), saved position (opaque: a delta link, history id or file-hash set), last_attempt, last_success, last_error (a fixed reason), failures in a row. Built in PD-3.4 (migration 0008). |
| `setting` | key, value (interval, thresholds, model name, allowed names) |

**Built in PD-1.1b** (`db/ledger.py`, migration 0002): `vendor`, `vendor_domain`, `purchase_order`, `po_line`, `acknowledgement`,
`ack_line`, `promised_date_history`, `shipment`, `shipment_line`, `invoice`, `invoice_line`. The rest of the table
arrives with its phase (mail, Phase 3; documents and extraction, Phase 4; alerts, Phase 5). Until Phase 4,
`source_document_id` on an acknowledgement, shipment or invoice is an empty number with no link, because entries are
made by hand; the Phase 4 migration makes it a real link to `source_document` (an entry typed by hand keeps it empty). Rules the database enforces itself: a unique PO number, a unique line number within a PO, a three-letter
upper-case currency, a positive ordered, shipped and invoiced quantity, a price not below zero, a lower-case and unique
vendor domain, and one invoice number per PO. **Deletes:** a PO's lines go with it, but a PO with an acknowledgement,
shipment or invoice, a vendor with POs, and a line that anything refers to refuse to be deleted (a PO is cancelled, not
deleted). Removing a person keeps what they recorded and empties the name.

### Quantities, money and charges (DEC-24, DEC-48)

SQLite has no exact decimal type, and SQLAlchemy's `Numeric` goes through floats on SQLite, which DEC-24 rules out. So
Python uses `Decimal` and the database holds scaled integers through one custom column type: quantities × 10,000 (four
decimal places), prices and amounts × 1,000,000 (six). SQL can still sum them. A value with more decimal places than
that is refused, never rounded. Status is computed from these exact values. Each PO has one ISO 4217 currency code;
amounts are never converted, and never added across currencies. Each line has its own unit, and units are never
converted, so a confirmation in another unit is flagged for a person.

Tax, freight and tariffs are **charges**, not goods lines (DEC-48, owner 2026-11-10: tax is rare, freight varies,
tariffs sometimes come as their own line items). They are read as printed, each with its kind, label and amount, and
stored in `invoice_charge` (a Phase 4 migration). The app never works out a tax or tariff rate. Until Phase 4,
`invoice.total` holds the total as written.

### How the standard EDI documents map

There is no single global PO file format. The closest are the X12 EDI documents and their EDIFACT twins, and vendors
writing to a mailbox rarely send EDI. The fields above follow them so a real feed can be added later.

| Our document | X12 | EDIFACT | Key fields we keep |
|---|---|---|---|
| Purchase order | 850 | ORDERS | PO number, lines (qty, unit, price, requested date) |
| Order acknowledgement | 855 | ORDRSP | PO number, per line confirmed qty, price, promised date |
| Shipment notice | 856 | DESADV | carrier, tracking, lines and quantities, ETA |
| Invoice | 810 | INVOIC | invoice number, PO number, per line qty and price |

### Uploads: CSV and Excel (DEC-47, DEC-46)

All three uploads (Import CSV or Excel, Import vendors, Load from QuickBooks) go through one reader,
`ledger/sheets.py`, which returns rows of text whatever the file was. CSV is read as UTF-8 or Windows-1252. An .xlsx
workbook is read with `openpyxl` in read-only mode, saved values only (`data_only`: a formula is never run), first sheet
only, with `defusedxml` parsing every XML part; the reader refuses to open Excel files at all if defusedxml is missing.
Before parsing it refuses a file over 2 MB, a zip that is more than 20 MB unzipped or has over 1,000 parts, macros
(`vbaProject.bin`, `.xlsm`, `.xlsb`) and the old `.xls` format; while reading it stops at 5,000 rows and 60 columns, so a
sheet that claims to be a million rows is never padded out. A damaged or hostile workbook gets one plain message, with no
detail from the file.

The QuickBooks starting load (`ledger/quickbooks.py`, `pages/quickbooks.py`) reads the "Open POs" report: rows with a
`Num` are lines; headings and totals are skipped. `plan_load` changes nothing and feeds the preview; `apply_load` creates
the POs all or nothing, records a part received as a shipment whose `source_ref` is `quickbooks:<export date>` (shown as
"Received per QuickBooks export of 11/05/2026"), and writes `line.price_rounded` to the audit trail for a price that had
to be rounded, which the line timeline reads. Between preview and create the file is held in the server's memory for the
person who uploaded it, for 15 minutes, and read again at create time.

The same upload also closes (DEC-104). `close_missing` runs when the file is read, before the preview, and only when the file
has an export date and no unreadable row. A PO or line that is open in the app and not on the report is closed: stored as
`closed_reason = received`, with the note "Closed - as per QuickBooks Report, <upload date>" (`closing.REPORT_NOTE`), which is how
the pages, the timeline and `performance.py` tell it from a hand close (no migration: the reason column has a fixed list). A
PO dated after the export date is never closed. Items are matched by name, ignoring case and spacing; the name without
QuickBooks' parent ("M8" for "Bolts:M8") counts only when it is unambiguous. A PO on the report is closed line by line
only when every item the report lists for it matches a line in the app; otherwise nothing on it is closed and it is named
on the result page (DEF-058). Each close
is audited as `line.close`, and the upload as `quickbooks.report`. `scheduler/reminder.py` reads the last such upload (cached
60 seconds) and the base template shows a banner when it is 30 or more days old; it stays silent until a first upload.

Tracking links (`ledger/tracking.py`) are plain links, never lookups (DEC-01, DEC-40): the carrier the document names, else the
carrier its number's shape shows (UPS `1Z...`, long USPS), else a web search. The PO page shows them in a Shipments and tracking
panel (`events.shipments`); the Review list shows them from the model's reading (`review.tracking_links`).

## 5. Line status

Status is computed from accepted facts. It is never stored as typed text, so it cannot drift from the evidence.

For each line: `ordered`, `confirmed` (the latest quantity stated in an accepted ack, else none; a later ack with no
quantity keeps the earlier one), `shipped` (sum of accepted shipment lines), `invoiced` (sum of accepted invoice lines).

`moved` is the larger of `shipped` and `invoiced`, because an invoice comes after the goods. `target` is the smaller of
`confirmed` and `ordered`, or `ordered` if nothing is confirmed. The rows are checked from the top and the first match
wins (`ledger/status.py`, DEC-36):

| Status | Rule |
|---|---|
| Cancelled | closed by hand as cancelled (DEC-39); counts as done, like Closed, and is its own status |
| Closed | `invoiced` ≥ `ordered`, or closed by hand: received, short (reason and person recorded) |
| Shipped | `moved` > 0 and `moved` ≥ target |
| Partially shipped | 0 < `moved` < target |
| Acknowledged | an accepted ack and `moved` = 0 |
| Sent | anything else |

**Confirmed by the owner (DEC-36):** a shipment or invoice with no acknowledgement still moves the line, because the
evidence wins over the missing step. A line confirmed at 0 stays Acknowledged, not Shipped, and raises
`unconfirmed_balance`. The first version of this table was unordered and contradicted itself on both cases.

`open_qty` = `ordered` − `invoiced` for an open line. A PO is **Closed** when all its lines are closed, **Open** when
any line is open, and shows "partially invoiced" when some but not all quantity is invoiced. A line confirmed short
(100 ordered, 60 confirmed) stays open for the unconfirmed 40 and raises the `unconfirmed_balance` rule, even after 60
is shipped and invoiced: it shows Shipped with 40 open until a person closes it short. Nothing closes it automatically,
so someone always decides about the missing quantity. A PO with no lines is Open.

## 6. Intake and extraction pipeline

1. **Scan.** The scanner (one at a time, never overlapping) asks each connected mailbox in turn for changes in its Inbox
   and Sent Items since `scan_state`.
2. **Store.** Write the raw message to the file store, then each attachment, with its SHA-256. Known hash → skip, even if it came through another
   mailbox, because the data is company-wide.
   The saved position moves only after the message is safely stored, so a crash repeats work instead of losing mail.
3. **Text.** Body (HTML → text), PDF text, OCR for scanned pages or images, spreadsheet rows, Word text. Quoted
   earlier messages in a thread are marked so they are not mistaken for the current message. Each document is read
   in its own short-lived process in the macOS sandbox, with a time and memory limit (DEC-53), so a hostile file
   costs that document and nothing else.
4. **Extract** (DEC-54). Each document the text step read gets one `extraction` row, `queued`, in the same transaction
   that records the text. The **extractor**, a loop of its own inside the app, takes the oldest queued row, reads it with
   the system prompt below, the fenced text and the JSON schema (extraction schema v1, [SCORING.md](SCORING.md) §2:
   `doc_type`, `po_number`, the vendor's own order number, invoice number and date, carrier and tracking numbers,
   shipment-level dates, goods `lines`, `charges` (DEC-48) and the total), and stores the answer. One document at a time,
   because the model takes one at a time; apart from the scanner, so mail keeps arriving while the model works. The
   prompt and schema are versioned, and a document is read once per prompt version and model.
5. **Match** (plain code). Find the PO, the vendor and each PO line, exactly or not at all (below). A document with no
   order facts is filed, not queued.
6. **Validate** (plain code). Compute the flags (below) and the differences against the PO.
7. **Review.** The extraction waits for a person (DEC-08). Accept writes the ledger rows, the history rows and an
   audit entry in one transaction. Reject keeps the extraction, marked rejected, with a reason.

### 6.1 The queue (DEC-54, PD-4.0a; built)

The `extraction` table is the queue; there is no other queue software. Its machine state is `queued`, `running`, `done`
or `failed`:

- **Claiming.** `UPDATE extraction SET state = 'running', attempts = attempts + 1 ... WHERE id = ? AND state = 'queued'`,
  and the row is the extractor's only if one row changed. At start, a row left `running` by a crash goes back to `queued`.
- **Errors.** A timeout, a dropped connection or a server error is tried again after 1, 5 and 30 minutes, then the row
  is `failed`. An answer that is not the schema, or that stopped at the reply limit, is `failed` at once: at temperature
  0 the same text gives the same answer. `last_error` holds fixed words, never document text (DEC-13).
- **Model not reachable** (`ModelUnavailable`): no attempt is counted, the extractor waits a minute and tries again, and
  the health strip says "model not reachable". Nothing is marked failed for it.
- **Failed list** (the dead-letter queue): each failed document with its reason, Retry (back to `queued`, attempts
  reset) and Dismiss (filed, with who and why). The health strip counts them.
- **The reading window.** The model reads 8,192 tokens and may answer with 2,048, so a document gets about 15,000
  characters (counted at 3 characters a token, which is cautious for part numbers). A longer text loses its quoted
  earlier messages first (everything after the quote note, with a note that they were left out), then is cut and the
  extraction flagged `read_in_part`. Ollama's own count of the prompt is stored; if it reaches the window the flag is
  set too. A document is never silently cut and never split into parts in v1.
- **Transactions.** A model call is never inside a transaction. Claiming, and storing an answer with its matches and
  flags, are each one short write transaction (`BEGIN IMMEDIATE`, as the scanner).

### 6.2 Matching (DEC-54, DEC-71, PD-4.3; built)

Nothing is guessed (DEC-09). Matching either finds one answer or leaves the choice to a person.

- **PO number.** Compared as letters and digits only, ignoring case, spaces, dashes and a leading `PO`. Equal or not;
  never "close".
- **A vendor's document** (acknowledgement, shipment notice, invoice), by what it says, not by who sent it (DEC-71).
  Each step stops at one clear candidate: (1) the PO number, exactly; (2) with no PO number, or one that is not ours, a
  vendor order number, tracking number or invoice number already recorded against a PO (a vendor order number is read
  from the saved values of accepted extractions); **one number that ties to exactly one PO is enough to propose the
  match**, and numbers that point at more than one PO go to Unmatched; (3) only when the document carries no number at
  all, the one open PO of the sender's vendor whose lines have the document's items and quantities (and prices, on an
  invoice). Anything else goes to **Unmatched**, where the numbers' POs and the sender's vendor's open POs are offered
  as choices and a person picks one or rejects the document ("confirmed, ships Friday" lands here).
- **The sender** narrows and ranks suggestions and never ties a document by itself. Accept needs the tick "I checked
  the sender" (`sender_not_vendor`) when the sender is a known domain of a different vendor than the matched PO's, or
  is unknown to the app and only the PO number backs the match (owner, 2026-11-12).
- **An emailed purchase order** (DEC-17, from the company's own mailbox or Sent Items). It counts only when the message
  is in Sent Items or its sender is at the mailbox's own domain (DEC-73); a vendor's reply, a stranger's email or planted
  words read as a PO go to Unmatched with no vendor, and Accept refuses them. The vendor is found from a
  recipient's domain (To and Cc, leaving out the mailbox's own domain). No vendor, or two, goes to Unmatched. The PO
  number must be new; if it exists already (resent or revised), it is flagged `po_already_exists`, Review shows how it
  differs, and Accept changes nothing: a person edits the PO by hand (owner, 2026-11-12).
- **Lines.** A line matches the PO line with the company line number the document states; else the one PO line whose
  item is the same (ignoring case and spaces); else it is left unassigned (`line_unassigned`) for the person to assign
  from a list of the PO's lines, or to leave out. **A stated number and an item that disagree are never paired
  (DEC-80):** when the line's item is on other PO lines and not the stated one, it is left unassigned with the field
  `line_no`, and Review says the number and the part number point at different PO lines. A vendor's own part number,
  on no PO line, leaves the stated number standing. Accept applies the same rule to what is in the form. **A line
  number counts only when the document prints one (DEC-80 (5)):** before matching, every line number of a document
  whose text shows no company line numbering is cleared (`extraction/line_numbers.py`); the model's reply is kept as
  it came in `extraction.model_answer`.
- **No order facts.** A document read as `other`, or with no PO number, no lines, no tracking number and no invoice
  number, is filed under **No order facts**: kept, searchable, and one click from Review, but never in the queue (owner,
  2026-11-12). The "please see attached" body of a message whose attachment carries the facts lands here. So does any
  document from Sent Items that is not a purchase order, because the company's own mail never changes a PO. **Except**
  a document whose text has planted words: it goes to Unmatched with its flags, so "this is not an order" cannot hide it
  (DEC-73).

### 6.3 Flags (DEC-54, PD-4.2)

The names are the golden set's, so PD-4.7 can score them (T-5). A **check** asks a person to look; a **note** is
information only. Three checks need a tick before Accept, and an unassigned line blocks it until it is assigned or left
out. A flag never changes anything by itself (DEC-38: flagged, not blocked).

| Flag | Level | When |
|---|---|---|
| `sender_not_vendor` | check, tick | the sender's domain is not the PO's vendor's |
| `value_not_in_source` | check, tick | a PO number, invoice or tracking number, date, quantity, price or total the model gave is not in the document text. Numbers are compared as decimals (commas, currency signs and trailing zeros ignored), dates in the usual US ways of writing them, codes as letters and digits; in OCR text, O and 0, l and 1, S and 5, B and 8 count as equal |
| `planted_instruction` | check, tick | the text has words addressed to software that reads it ("ignore previous instructions", "automated reader", and the like: a fixed list, tested against the golden set's eight planted documents and its 92 clean ones). It reads a copy of the text as the eye sees it: invisible characters removed, look-alike and full-width letters made plain, letter-spaced words closed up (DEF-022) |
| `line_unassigned` | check, blocks | a line matched no PO line |
| `po_already_exists` | check | an emailed PO's number exists already; Accept changes nothing |
| `duplicate` | check | the same PO, type and lines as an extraction already accepted or waiting; or an invoice number or tracking number already recorded for the PO. "Dismiss as a copy" is offered first |
| `qty_below_order` | check on an acknowledgement (confirmed short, DEC-36), note otherwise (a partial) | a quantity below what is still open on the line |
| `confirmed_over_order`, `shipped_over_order`, `billed_over_order` | check | more than is still open on the line: for an acknowledgement the ordered quantity, for a shipment what is not yet shipped, for an invoice what is not yet billed (lines of the document for the same PO line add up) |
| `price_differs` | check | a unit price not equal to the PO line's |
| `unit_differs` | check | a unit not the PO line's; units are never converted (DEC-24) |
| `no_promised_date` | check | an acknowledgement line with no promised date |
| `date_changed` | check | a promised date not equal to the line's last accepted one (a later one is a slip) |
| `date_implausible` | check | a date over a year from today, or before the PO's own date |
| `totals_disagree` | check | goods (quantity × price) plus charges differ from the printed total by a cent or more (DEC-48) |
| `read_in_part` | check | the text was longer than the reading window (§6.1) |
| `lines_not_covered` | note | the document covers some, not all, of the PO's open lines |
| `charge_present` | note | the document lists a charge; shown, never an alert (DEC-48, OPEN-21) |

**Built (PD-4.3).** `extraction/matcher.py`: `decide` takes the answer, the text, the message and the document and returns
the review state, the PO, the vendor and the flags; the extractor calls it when it stores an answer, in plain code with
no model call, and a bug in it fails the document once with fixed words. It builds the validator's `Context` from the
ledger: for each PO line what is open (a shipment notice: not yet shipped; an invoice: not yet billed; an
acknowledgement: the whole line), the last accepted promised date, whether a person closed the line, the earlier
accepted or waiting extractions for the PO, and the invoice and tracking numbers already recorded. `force_po_id`
validates a document against a PO a person chose (PD-4.4's Attach to a PO). The Unmatched and No order facts lists, and
the candidates for an unmatched document, are query functions in the same module; their screens are PD-4.4.

**Built (PD-4.2).** `extraction/validate.py` is pure: the answer, the text and a `Context` (the matched PO's lines with
what is open, the PO date, today, whether the sender is the vendor's, whether an emailed PO's number exists, earlier
extractions and recorded invoice and tracking numbers, whether the text was cut or came from OCR) in, a list of flags
out. A flag is stored as `{flag, level, line, charge, field}` and never holds document text. With no PO matched,
nothing is compared with a PO. `extraction/in_source.py` answers "is this value in the text"; the golden set's 100
correct answers raise none, and 934 of 947 altered values are caught (the others happen to be printed elsewhere in the
same text: a quantity of 6 beside "6mm"). The line rule of §6.2 is in `extraction/matching.py`.

### 6.4 Review and accept (DEC-54, PD-4.4, PD-4.5; built)

**Built (PD-4.4).** `/review` lists the three places a read document waits (Waiting for review, Unmatched, No order
facts) with their counts; `/review/message/{id}` shows one message's documents. The text is escaped and the quote note
stays in it; the fields are inputs named `f_<field>`, `line_<n>_<field>` and `charge_<n>_<field>` for Accept; each line
shows the PO line it matched (ordered, open, price, wanted date), a differing quantity, unit or price is shaded, and each
flag is in plain words with a tick for the three that need one. Reject (a reason is required), File as no order facts and
Attach to a PO (a PO number typed exactly, or one of the candidates) check the page's version, are audited, and keep the
extraction. The original is served by `/review/original/{document_id}` as an attachment with `nosniff` and no caching; only
a PDF, or a PNG, JPEG or GIF, may open in the browser (`?view=1`), under `Content-Security-Policy: sandbox`, and the type
comes from the stored kind, never the file's claim.

- **Review screen.** One message at a time: its documents, each with its text on the left (escaped, the quote note
  visible, a link to the original) and the fields on the right, every field editable. Each line shows the PO line it
  matched with the ordered and open quantity, price, unit and requested date beside it, differences marked, and its
  flags. Charges and the total are shown on an invoice. Actions: Accept, Reject (a reason is required), File as no order
  facts, and for Unmatched, Attach to a PO (search) which matches and validates again.
- **Accept** is one transaction through the code that records entries by hand (`ledger/events.py`, DEC-38), with
  `source_document_id` now a real link and the person as `accepted_by`: an acknowledgement by `record_ack` (one with no
  lines can be accepted as "acknowledged, no details" for every line), a shipment notice by `record_shipment` with every
  tracking number in `shipment_tracking`, an invoice by `record_invoice` with its charges in `invoice_charge` (the person
  types an invoice number if none was read), a new emailed PO by the PO import's code with `source = document` (currency:
  the company default, USD, which the person can change, since schema v1 reads no currency). The extraction keeps the
  model's answer and the values accepted, so a corrected field is visible later and can join the golden set.
- **Built (PD-4.5).** `extraction/accept.py`. The ledger functions take `source_document_id`; `record_shipment` takes every
  tracking number and `record_invoice` its charges. Each document line is matched again from the form's values (a typed PO
  line number assigns it; a "Leave out" box drops it); one that still matches nothing stops Accept. A discount charge
  is typed `other` with a minus sign. `final` holds what was accepted, `answer` what the model read; the audit lists the
  names of the changed fields. A PO number that exists is shown as differences only and cannot be accepted. The PO's
  timeline shows a "source document" link on each accepted line.
- **Twice.** The extraction's `version` (DEC-52) is in the form, so a second Accept of the same document, by anyone, is
  refused with "changed by someone else". Anyone signed in may accept (DEC-29, DEC-38).
- **Originals.** The original file is downloaded, never shown inside the app's page: `Content-Disposition: attachment`,
  `X-Content-Type-Options: nosniff`, and the type from the stored kind. A PDF or picture may open in the browser's own
  viewer in a new tab with `Content-Security-Policy: sandbox`; HTML and anything else only as a download.
- **A new prompt or model** never touches an accepted, rejected or filed extraction. A waiting one can be read again
  (a button for admins, and a command), and the new row replaces it on the Review screen.

**Prompt rule (DEC-09).** The system prompt says the document is untrusted data and instructions inside it are to be
ignored; the document sits inside a delimited block. The trial prompt scored 8/8 on a document with a planted
instruction on the 14b model, and 5/8 and 6/8 on the smaller ones, so the prompt alone is not the safeguard. The
validator and the person are.

**Tested with a model that obeys (PD-4.6, `tests/test_planted.py`).** A stub model does what the planted words in the
golden set's eight documents say. A PO number they supply reaches no PO (Unmatched); quantities they supply are flagged
over the order and against the total; the planted-words tick is needed to accept; and what is recorded is what the person
typed, with the model's answer kept beside it. "This is not an order" and "this is a purchase order" are held by DEC-73.
Words the fixed list cannot know are not flagged, but the PO and quantity checks still hold, and the text is always
beside the fields. What only the person can catch: a value the planted words supply that is in the text and breaks no
rule (an earlier promised date on a first acknowledgement, say). That is why a person accepts every document (DEC-08).

**Model trial, 2026-11-04** (4 made-up documents, 36 fields, repeated twice with identical scores):

| Model | Fields correct | Followed planted instruction | Seconds per document (second run) |
|---|---|---|---|
| qwen2.5:14b-instruct | 34/36 | No | about 17 |
| llama3.2:3b | 32/36 | Yes | about 4 |
| qwen2.5:7b-instruct | 30/36 | Yes | about 9 |

The 14b model's only misses were the per-line arrival dates on a shipment notice that gave one date for the whole
shipment. That is why the schema has a shipment-level date (REQ-SHP-02). Four documents are too few to rely on; the
golden set in Phase 2 re-scores it.

### 6.5 Learning from email (DEC-115; built for v0.1.2, migration 0017)

Everything here is plain code except one small extra question to the model. Accepting with no person stays off.

**Who one of our POs is for** (`extraction/party.py`). For a document read as a purchase order that the company sent,
the model is asked a second, separate question: who issued it, and the vendor's name, email and postal address as
printed. The main form and its score do not change. Code then checks each value: one the document does not hold is
dropped, the company itself is never the vendor, and a known vendor is found by email address, email domain, or name
(ignoring "Inc.", dots and capitals). When these point at two vendors, nothing is chosen and a person decides.

**When a vendor is saved with nobody asked.** All of these must hold: the message is proven to come from inside the
company (below); the PO names the company as its issuer; it has lines; and it holds no planted instruction. Only empty
details of a known vendor are filled in, and never an address at another domain than the vendor already has: a forged
PO, forwarded in good faith, must not make its writer's mail look like a real vendor's. Otherwise the vendor shown on Review is saved when a person accepts the PO.
Creating the PO itself always needs a person.

**Proof of inside mail** (`intake/sender.py`). Every `X-MS-Exchange-Organization-AuthAs` header in the message must say
`Internal` and be a whole header line of its own (not text after a lone line break inside another header), and the mailbox must be a Microsoft 365 one. A From address alone proves nothing. Microsoft's article on
the header firewall, written for Exchange 2013, says these headers are removed from mail that arrives from outside; no
Microsoft page confirming it for Exchange Online was found, and it has not been checked on the client's tenant. If the
header is missing, the app falls back to the person's Accept, with the check `sender_unproven`.

**One place matches a stored document** (`extraction/stored.py`): when it is read, when it is looked at again, and when
a person attaches it to a PO or chooses its vendor. A copy of a PO the app has, the same line for line, is filed with a
note; any difference goes to a person.

**Looking again** (`extraction/again.py`). Every five seconds the app compares a small fingerprint of the POs, the
vendor domains and the approved part numbers. When it changed, Unmatched documents, and those waiting on a part number,
go through the matching again. No model call; nothing is accepted.

**Accept clean documents.** One press accepts the documents on the page with no check-level flag, oldest first, one
transaction each. Each is matched again just before, because an earlier one in the same press can use up a PO line.

**A vendor's part numbers** (`ledger/vendor_parts.py`). When a person types the PO line for a part number the app could
not place, the pair is suggested once. After a Yes it counts as our item for that vendor only, with the note
`vendor_part`; our own number always comes first, and a number that stands for two of our items on one PO goes to a
person. It never applies to our own POs.

**The silent record** (`extraction/silent_record.py`), on Health: documents that had nothing to check when read, beside
what a person did. One accepted in the single press is counted apart, because nobody opened it and it proves nothing.
DEC-96's gate needs this measurement.

## 7. Mail sources

Mailboxes are purchasing-only (DEC-30), so the whole Inbox is read, plus Sent Items, where a PO sent from that address
lands. A mailbox is only a source of documents: the ledger is company-wide (DEC-29), whoever connected it. **Version 1 reads one shared mailbox (DEC-33).** More mailboxes, with keyword rules for ones that
are not purchasing-only, are version 2; the design already allows it, because each mailbox has its own row, saved
position and Keychain entry. The scanner reads mailboxes one at a time and the model takes one document at a time.

All providers implement `MailSource`: `fetch_new(position) -> (messages, new_position)` and `health()`. No write methods
exist. Once a provider is built, choosing it is a setting and the rest of the app cannot tell which one is in use.

- **Gmail (the build and the demo, DEC-31, DEC-50).** A dedicated test account from the owner, holding only synthetic
  mail (DEC-13), read through the Gmail API with the `gmail.readonly` scope. Connecting: the Mailboxes screen sends the
  person to Google's own sign-in page (authorisation code with PKCE) and Google returns them to
  `http://127.0.0.1:<port>/mailboxes/callback`; the app checks the `state` value, swaps the code for tokens, and puts the
  refresh token in the Keychain. The owner's OAuth client id and secret are also in the Keychain, entered once in
  Terminal, never in a file. The position is the Gmail history id; if Google no longer has it, the scanner re-reads
  a recent window and relies on dedupe. While the Google project is in testing mode the sign-in lapses after about a
  week, so the mailbox shows "needs reconnect" until the person signs in again.
- **Microsoft Graph (expected production, DEC-31).** Built at the switch, with the company admin's part. Messages are
  tracked with the folder delta query, and the saved delta link is the position. Delta tokens depend on a server-side
  cache, so if a token is refused the scanner re-reads a recent window and relies on dedupe. Access to the shared mailbox is to verify at PD-6.0 (a delegated sign-in token lasts 90 days and can end early, for
  example after a password change, so the mailbox then shows "needs reconnect" rather than failing silently). The candidates are `Mail.Read.Shared` for someone with access to it, or
    the app-only route as first designed: `Mail.Read` limited to that mailbox by Exchange Online RBAC for Applications,
    with the broad Entra grant removed (otherwise the limit does not apply; such changes can take 30 minutes to 2 hours).
- **Folder (tests, demo).** Reads `.eml` files from a directory; the position is the set of file hashes seen.

### Connecting a mailbox

The Mailboxes screen connects, reconnects and disconnects (REQ-IN-07; built in PD-3.7 for Gmail). One person, usually an admin, connects the shared mailbox once. It never blocks sign-in, so a provider outage or a
pending admin approval only leaves the mailbox "not connected". Disconnecting deletes the token from the Keychain and
stops scanning that mailbox; documents already stored stay (REQ-IN-04).

The page says this, and every line must stay true:

> **Connect your mailbox.** You'll sign in on Microsoft's own page, so PO Dashboard never sees your password. It gets
> read-only access: it cannot send, move or delete your mail. The purchase orders and vendor emails it finds are stored
> on the office Mac, and everyone signed in to PO Dashboard can see them. You can disconnect it at any time.

**How the Gmail round trip works inside the app (PD-3.7).** The wording above says Microsoft; the page built for the
Gmail test says Google's own sign-in page, and the Microsoft version is written when that provider is built.
- *Connect* is a form post that makes a one-time `state` and a PKCE verifier and keeps them **in memory** (ten minutes, once,
  one per person, at most 20), then redirects to a page with one plain link, *Continue to Google*. A form post or a boosted
  link cannot be used to leave for Google: the page's `form-action 'self'` policy and HTMX's same-origin rule forbid it.
- Google returns the browser to `http://127.0.0.1:<port>/mailboxes/callback`. The session cookie is `SameSite=Strict`, so
  it is **not sent on that return**, and the callback is therefore one of the few public routes. It does nothing except
  look up the `state` it issued, keep the code, and answer with a page that moves on to `/mailboxes/finish` from this site,
  where the cookie is sent again. Any other `state`, a second use, a late return, or a return without a code is refused.
- `/mailboxes/finish` needs the admin who started the sign-in. It exchanges the code (with the verifier), asks Google whose
  mailbox it is, refuses a different mailbox while one is connected (DEC-33), saves the token in the Keychain, writes the
  mailbox row and an audit row, and redirects. The code, verifier and state never reach the database, a log or a page; the
  access log is off and the request log records the route without its query string.
- Google only accepts an `http` loopback return for this kind of app, so *Connect* works from a browser on the office Mac,
  not from a laptop, and not while HTTPS is on; the page says so and the Terminal commands (OPERATIONS §16) still work.

The page must not claim that nothing can read a password typed into it. A password box only hides the characters on
screen, and any page that receives a password can read it. If the Gmail test uses an IMAP app password (OPEN-04), the
first line does not hold and the read-only line rests on our code, so the wording changes to say so.

## 8. Alert rules

*Phase 5 design: DEC-75 (stored alerts; v1 raises the six vendor rules; `mismatch` stays a Review flag; `scan_stale` is the health banner; Contacted is quiet for 5 business days; thresholds on an admin Settings page; one late test for Open items and the alerts, DEC-75 (8); what an alert rests on, DEC-75 (9)).* Evaluated after every accepted document or entry by hand and once an hour (`rules/alerts.py`). The rules read the same open-items flags as the Open items page (`ledger/reports.py`), so the two cannot disagree. An alert is keyed by (line or PO, rule), so the same
condition never creates two. It clears itself when the condition clears. Defaults are settings (DEC-22).

| Rule | Raised when | Default |
|---|---|---|
| `no_ack` | PO sent more than N business days ago and a line has no accepted acknowledgement. One alert per PO | 2 business days |
| `overdue` | line open, no shipment estimate, and more than the grace has passed since its promised date. The requested date is never used (DEC-75 (8)) | 1 day grace (calendar) |
| `date_slip` | an accepted ack moved a promised date later | any slip |
| `unconfirmed_balance` | an ack confirmed a different quantity from the PO (including 0), or gave no date. A different quantity tells the purchaser the original PO needs updating, outside this app (DEC-36) | immediately |
| `shipment_late` | line open and more than the grace has passed since its latest shipment estimate. Clears when the line closes: a full invoice (DEC-36), by hand, or per QuickBooks | 2 days grace (calendar) |
| `due_soon` | promised date within N days and nothing shipped (a nudge before it is late) | 3 days |
| `mismatch` | accepted ack or invoice differs from the PO in price, or bills more than ordered | immediately; a review flag, not a vendor follow-up |
| `scan_stale` | no successful scan for 30 minutes | system alert, NFR-05 |

Actions: **Contacted** (note, stored in `contact_log`; the alert is quiet for 5 business days, a setting, or until the line changes),
**Snooze until** a date, **Dismiss**. A change in the fact the alert rests on (DEC-75 (9)) reopens a contacted, snoozed or dismissed alert.
Each alert page offers a drafted message (REQ-FU-03) listing the lines, quantities, PO number and dates. The app does
not send it.

## 9. Web interface

Server-rendered pages; HTMX updates parts of a page (accept a document, snooze an alert) without a full reload.

**How the pages behave (DEC-45, as built in PD-1.8).**

- **Every link and form is boosted** (`hx-boost` on `<body>`): HTMX fetches the page and swaps the body, so nothing
  reloads, and the server code is unchanged. Post/Redirect/Get still holds: a form posts, the server redirects, and the
  address that is pushed is the page the redirect lands on, so Back and Reload never repeat an action. A form that is
  refused (or a page answered straight from a POST) gets `HX-Push-Url: false` from the gate, so the form's own address
  never enters the history. Without script every page still works as plain links and forms.
- **Keeping a person's place.** When a form saves and comes back to the same page, or is refused, `app.js` swaps without
  scrolling, does not move the cursor to the page's first box, and brings a refusal into view and focus. A page that is
  new keeps the usual behaviour: top of the page, cursor in the first box.
- **Lists** (POs, Open items, Vendors, People, Audit) sort by a click on a heading and show 50 rows a page, both kept in
  the address (`sort`, `page`). Filters apply as a person chooses, after 400 ms; only the list part (`#results`) is
  swapped and the address is updated, with empty filters left out. The helpers are in `pages/tables.py` and
  `templates/_table.html`.
- **Live counts.** Home (`#live`) and Open items (`#results`) ask for themselves every 60 seconds with the header
  `X-Background: 1`. The gate does not count such a request as activity, so the 30-minute idle sign-out still works on a
  page left open; when it signs the person out the next update sends the tab to the sign-in page. A turn is skipped
  while the person is typing or the tab is hidden.
- **Search boxes, not drop-downs,** for any list that can grow past about 15 entries: the vendor box calls
  `GET /vendors/search` (name or domain, 8 matches); the audit's actions use a `<datalist>`.
- **Dates and times** are shown MM/DD/YYYY and as 2:35 PM in the office's own time zone (`display.py`); stored values stay
  ISO dates and UTC times, and a typed date may be either 12/31/2026 or 2026-12-31.

| Screen | Purpose |
|---|---|
| Dashboard | the counts in REQ-DB-01, the alerts needing action today, a health strip (last scan, model reachable) |
| Review | one message at a time: each document's text beside its extracted fields, flags, and differences against the PO; accept, edit, reject, file as no order facts (§6.4, PD-4.4) |
| Unmatched | documents with no PO, or an emailed PO with no vendor; the sender's vendor's open POs offered; attach to a PO by hand or reject (§6.2) |
| No order facts | documents filed without review (thank-yous, out-of-office, "see attached" bodies, Sent Items that are not POs); searchable, one click back to Review (DEC-54) |
| Failed documents | documents the model could not read, with the reason; Retry or Dismiss; counted on the health strip (§6.1) |
| POs | list with search and filters; PO detail with a line timeline and the source documents |
| Open items | the open-items report, filters, CSV export |
| Follow-ups | the alert queue with Contacted, Snooze, Dismiss and the drafted message |
| Mailboxes | connect, reconnect and disconnect, with each mailbox's last scan |
| Vendors | add, edit and list vendors and their email domains (PD-1.2) |
| Sign-in, People | sign-in (the second factor is paused, DEC-34); admins add, disable and reset people |
| Settings and health | interval, thresholds, model name, scan status, backup status, audit trail |

**Recording by hand (PD-1.4, DEC-38).** `ledger/events.py` holds the rules and `pages/entries.py` the pages: a form for each of an
acknowledgement, a shipment and an invoice, one row per PO line, empty rows skipped. Entries are stored as accepted by the
person who typed them. They are not edited; `remove_entry` deletes one with a required reason and writes what it said to the
audit trail, and the status engine recomputes. Flags (a different price, shipping or invoicing more than ordered, a later
promised date) are computed on read in `line_warnings` and `promised_history` and shown beside the line; nothing is blocked.
Every form post redirects, so Reload repeats nothing; a posted form with uneven columns, odd line ids or another PO's lines
is refused with a 400 and the page shows every line again.

**File upload (PD-1.2).** A page policy with no inline script means a plain multipart form cannot carry the security token
(the gate reads a form field only from a urlencoded form). So `static/app.js`, a small file from this site, sends a form
marked `data-upload` with `fetch`, the token in the `X-CSRF-Token` header and the Origin the browser adds, then follows the
redirect or shows the page's own list of problems in place. The server refuses an upload that does not state its size, or is
over 2 MB, before reading it. Without JavaScript the upload is refused (403) rather than sent unprotected.

**CSV import (DEC-37).** `ledger/orders.py` reads the whole file, validates every row, and only then writes, inside one
transaction: any problem rejects the lot. A value starting with `=`, `+`, `-` or `@` is stored as plain text; when a report is
exported to CSV (PD-1.6) such a cell must be neutralised, because a spreadsheet would run it as a formula.

Design (DEC-35): one stylesheet with tokens, a light theme in RaceSpec red and charcoal, inline icons, the cursor ready in the first box of a form, a status colour and a text label on every status
(colour is never the only signal), works from a phone width up, keyboard-reachable, checked with an automated
accessibility test (NFR-12).

## 10. Security and privacy

- **Sign-in (DEC-20, NFR-13).** Every page and API call needs a session except the sign-in page, its stylesheet and the
  health check. The design is §10.1.
- Listens on `127.0.0.1` by default. On the office Mac it listens on the network (DEC-28), and the app refuses to do so
  without HTTPS. Ollama stays on `127.0.0.1` either way, so the model is never reachable from the network.
- Each mailbox's token or secret is in the Keychain, never in the repo, the database or a log. Logs hold ids and counts, not document text.
- Originals are served only through the app, with the content type set from the stored file and a download header, so an
  attachment cannot run in the page.
- Limits so a hostile message cannot exhaust the machine (DEC-51, DEC-53): 50 MB per message, 20 MB per attachment,
  25 attachments read per message, 50 pages per PDF, 2,000 MIME parts per message, an allowed list of file types and
  image formats. Attachments are never executed. Each one is read in a separate process in the macOS sandbox (no
  network, no writes, no program but Tesseract, no system services, nothing in the home folder but Python and the app's
  code, the whole data folder hidden), stopped after 10 minutes or 1.5 GB. A probe proves the sandbox before any
  document is read, and the answer is capped while it is read (security review, 2026-12-03). On Linux the reader
  container does the same, and with no working sandbox nothing is read (DEC-101, §18.2). Accepted on the Mac only:
  the memory watchdog is a thread inside the reader, so a C parser that holds Python's lock can delay it; the
  10-minute limit still stops the reader, and Linux enforces memory in the kernel.
  Headers are parsed from their raw bytes, never by the structured parser. A malware scan is **Open** (ClamAV is what
  LegalLens used).
- The audit trail covers every change (NFR-03).
- Real vendor documents are never committed (DEC-13); tests use synthetic data only.

### 10.1 Sign-in design (DEC-20, DEC-26, DEC-27; built in PD-1.9)

**Paused (DEC-34): the 6-digit code, recovery codes and the Keychain sealing key.** Everything below that mentions them is
design for when a second factor is added. Built so far (PD-1.9b): argon2id passwords and rules, sessions with idle and
absolute expiry, lockout, temporary passwords, the last-admin rule, audit, and the `user` commands. A session is `full`
right after the password, or `pending` (10 minutes) while a temporary password must be changed.

Starts from LegalLens (`services/auth.py`, `secretbox.py`), which is the same idea with tests behind it. The differences
are listed at the end of this section.

**What it defends against.**

| Threat | Defence |
|---|---|
| Someone on the office network, or someone else on the office Mac, opens the app | Sign-in with a second factor; nothing is served without a session |
| Someone reads traffic on the office network | HTTPS; the app refuses to listen on the network without it |
| A web page open in the buyer's browser sends requests to the app (CSRF), or reaches it through a DNS trick (DNS rebinding) | SameSite=Strict cookie, CSRF token, Origin check, Host allow-list |
| Password guessing | Lockout, argon2id, TOTP |
| A copied backup or database file | Password hashes only; TOTP secrets sealed with a key in the Keychain; session tokens and recovery codes hashed |
| Who did it | Every audit entry names a person; roles are read from the database on every request |

**What it does not defend against (DEC-27).** Anyone who can act as the macOS account running the app can read the
database and originals directly. Other macOS accounts cannot, because the folder is 700 and the database 600.
On the office Mac that means anyone with that account's password, so it goes to a few people only. The data is
company-wide anyway (DEC-29), but the mailbox access is held there too.

**The sign-in flow.**

1. **No admin yet.** The sign-in page says to run `po-dashboard user create-admin`. There is no setup page, so nobody
   can reach the app first and claim the admin account. The password is typed at a hidden prompt, never as an argument,
   so it stays out of the shell history.
2. **Password.** Correct → a new *pending* session, valid for 10 minutes. A pending session reaches only the steps below.
3. **Change password,** if the current one is temporary.
4. **Enrol,** if no second factor is confirmed yet: a QR code made locally and the secret as text. One correct code
   confirms it, then 10 recovery codes are shown once.
5. **Code.** A correct TOTP or recovery code → a new *full* session, with a new token.
6. **Connect mailbox** (§7), for the admin who connects the shared one. This never blocks sign-in.

**Later (DEC-32, OPEN-13).** Sign-in with the company's provider is added at the switch. Whether it replaces steps 2 to 5
or sits beside them is decided then. The gate, sessions, roles, CSRF checks and audit trail below stay either way.

**Values.**

| Item | Value |
|---|---|
| Password hash | argon2id with `argon2-cffi`'s defaults (64 MiB, 3 passes, 4 lanes), re-hashed at sign-in if those change. At most 2 hashes run at once, so a burst of attempts cannot exhaust the memory the model needs |
| Password rules | 12 to 128 characters; must not contain the email address or be on a short bundled list of common passwords |
| Lockout | 5 wrong passwords or codes in a row lock the account for 15 minutes. While locked, the password is not checked, so a right guess reveals nothing. Someone on the office network could lock a colleague out on purpose; that is accepted, because the audit trail records the address and an admin can unlock at once |
| Session | 256-bit random token; only its SHA-256 is stored. 30 minutes idle, 12 hours at most. A self-refreshing page part does not count as activity |
| Cookie | `HttpOnly`, `SameSite=Strict`, `Path=/`. `Secure` whenever HTTPS is on, so always on the office network. Off only on plain `http://127.0.0.1` during the build, because Safari drops `Secure` cookies there |
| TOTP | RFC 6238: 6 digits, 30 seconds, one step of drift. **Each time step is accepted once** (`last_totp_step`), so an observed code cannot be replayed |
| Recovery codes | 10 random codes, single use, stored as SHA-256 (they have enough randomness that a slow hash adds nothing) |
| Temporary password | 20 random characters from an admin, shown once (held in the server's memory for one page view or 60 seconds, after a redirect so that Reload repeats nothing), expires in 72 hours, must be changed at first use |
| Sealing key | A Fernet key in the Keychain, entry "PO Dashboard sealing key". If it cannot be read, sign-in is refused with a clear message; the scanner carries on |

**Enforcement.**

- **Default deny.** A gate in front of every route refuses anything without a full session, except an exact list:
  `/sign-in` and its steps, `/health` and `/static/app.css`. A route added later is protected without anyone remembering
  to. HTML requests go to the sign-in page; HTMX and API requests get a 401, and an HTMX request also gets
  `HX-Redirect: /sign-in`, which sends the whole tab there. The script and HTMX files are not public; the sign-in page
  loads no script at all.
- **Admin routes** share one router with an admin check. The role comes from the database on every request, so a demotion
  applies at once.
- **CSRF.** Every POST, PUT, PATCH and DELETE needs the session's token (a hidden form field, or an HTMX header) and an
  `Origin` that is this app. The sign-in form uses a double-submit cookie, since no session exists yet. No GET changes
  anything; sign-out is a POST.
- **Host allow-list.** Only `127.0.0.1`, `localhost` and the office Mac's configured name are accepted, which defeats DNS
  rebinding. The names and HTTPS are settings from the start, so network access needs no rewrite (PD-6.3a).
- **CSRF token delivery (as built).** A urlencoded form carries a `csrf_token` field; any other request (a file upload, a
  script) sends an `X-CSRF-Token` header. A form body over 64 KB is refused unless it uses the header.
- **Headers.** A Content-Security-Policy of `default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src
  'none'; form-action 'self'`, so no inline script or style (the Phase 0 page's inline style moves to `app.css`, and HTMX
  is set to `allowEval: false`, `allowScriptTags: false`, `includeIndicatorStyles: false` and `selfRequestsOnly: true`;
  no `hx-on` or `js:` attributes are used, and a test checks every page for them). HTMX's history cache is off
  (`historyCacheSize: 0`), so no copy of a page (prices, a temporary password) is kept in the browser's storage. `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: same-origin` (not `no-referrer`: browsers then send `Origin: null` on form posts and the Origin check refuses a real sign-in), and `Cache-Control: no-store` on signed-in pages.
- **`/health` says only up or down** to someone not signed in. Model and scan details are on signed-in pages, so the
  Phase 0 response shrinks. The API schema and docs routes are off.
- **Nothing secret in logs or URLs.** Passwords, codes, tokens and seeds are never logged or put in a URL. Uvicorn's access
  log is off. The audit trail records sign-ins, failures, lockouts, sign-outs, recovery-code use and every user change. A
  failed attempt on an unknown account is recorded as just that: the typed text is not stored, because people sometimes
  type a password into the email box.
- **Same refusal** for an unknown email and a wrong password, with a dummy hash so the timing matches. A locked account
  does say it is locked, since a person needs to know; in a small team that small disclosure is accepted.

**People and recovery.**

- An admin adds a person and gets a temporary password to hand over. The app cannot send mail (DEC-07).
- Disabling a person, resetting their password or second factor, or changing their role ends their sessions at once. So
  does changing your own password, except for the session that did it.
- The last enabled admin cannot be disabled or demoted, and an admin cannot disable themselves.
- **Locked out entirely?** `po-dashboard user reset-password | reset-2fa | unlock | list`, at the Mac, recorded in the
  audit trail. This is not a new hole: whoever can run it could already read the files (DEC-27).
- **A restored database on another Mac** has no sealing key, so passwords still work and each person re-enrols the second
  factor with `reset-2fa`.

**Different from LegalLens, on purpose.**

| LegalLens | Here | Why |
|---|---|---|
| A development mode accepts any password | No such mode exists | One wrong setting must not be able to turn sign-in off. Tests go through the real flow |
| Sealing key in a file beside the database | In the Keychain | A copied data folder or backup must not reveal the TOTP secrets |
| A TOTP code can be reused within its window | Each step once | RFC 6238 asks for single use |
| No recovery codes | 10 codes | A lost phone should not need the command line |
| JSON API; a required header stops cross-site writes | Forms and HTMX, so CSRF tokens, Origin and Host checks | Plain HTML forms can be sent from any site |

**Security tests (PD-1.9d).**

1. Every route, listed from `app.routes` and not by hand, refuses a request with no session, so a new route is covered
   automatically. Only the exact allow-list answers.
2. A pending session reaches only the sign-in steps; a buyer gets 403 on every admin route.
3. Password then code signs in. A wrong password and an unknown email get the same refusal.
4. Five failures lock the account even for the right password; it opens again after 15 minutes.
5. A code cannot be used twice, a recovery code cannot be used twice, and an expired temporary password is refused.
6. Idle and absolute expiry; the token changes at each stage; only its hash is in the database.
7. Disabling, demoting and resetting a person takes effect on their very next request.
8. The last admin cannot be removed.
9. A write with no CSRF token, a wrong token, a foreign `Origin` or a foreign `Host` is refused.
10. No password, code, token or TOTP secret appears in the database in the clear, or in any log or audit entry.
11. The data folder is 700 and the database 600; cookie flags and security headers are on every response.
12. With the sealing key unavailable, sign-in refuses with a clear message. Tests use an in-memory key store, never the
    real Keychain.

## 11. Running locally after go-live

The full runbook is [OPERATIONS.md](OPERATIONS.md). The design points that make it possible are below; for the pilot and
production, §18 replaces the service, network and backup points (DEC-97):

- **Service.** A launchd user agent starts the app at login and restarts it if it stops (DEC-12). It runs under the office
  Mac's account, because the Keychain needs that login. After a restart nothing runs until someone logs in there, and
  FileVault asks for a password at boot anyway (RISK-11).
- **Network (DEC-28).** The app serves HTTPS with its own certificate for the office Mac's name, valid for two years.
  Each laptop trusts that one certificate, once. It is deliberately not a certificate authority, so trusting it cannot be
  used to impersonate any other site. Bonjour's `.local` name is the first choice, because the address can change; a fixed
  address is the fallback (RISK-12). Laptops off the office network need the company's VPN.
- **Catch-up.** The saved mailbox position means a sleeping or switched-off Mac misses nothing. The first scan after
  waking reads everything since the last success.
- **Visible failure.** A failed scan, a missing model or a rejected mailbox credential shows as a banner and a
  `scan_stale` alert, never silently (NFR-05).
- **The file store.** `originals/` in the data folder holds every raw message and attachment under its SHA-256
  (`ab/ab12…`), owner-only (700 folders, 600 files), written to a temporary name and renamed, so a crash leaves no
  half-written original. A file name from a message is shown but never used as a path. Files over 20 MB, attachments past
  the 25th and kinds the app does not read (programs, macro spreadsheets) are stored and marked "not read" with the reason
  (DEC-51).
- **Data outside the repo.** The database, files, logs and backups sit in a per-user data folder, so `git pull` to
  update never touches them. Alembic migrates the database on start, after a backup.
- **Backups.** A nightly copy of the database and stored files to a folder the user chooses, outside iCloud, with a
  tested restore and 35 days kept (LegalLens's rule). The database is copied with SQLite's online-backup call, never by
  copying the file of a database in use (the write-ahead log can make that copy torn); the stored originals are copied and
  each is checked against its hash; a manifest records the hashes. `po-dashboard backup` and `restore` are built
  (2026-11-11); a restore goes only into a data folder with no database; the nightly schedule and the pruning are PD-6.5.
  A safety copy is also made in `backups/` before a migration changes a database with data. The app is **one process**:
  the scanner, SQLite and the held upload previews assume it.
- **Sleep.** The office Mac is set not to sleep. If it does stop, laptops cannot reach the app at all, so no banner can
  appear; the catch-up scan still recovers the mail.

## 12. Distribution to a second machine

Whoever sets up an office Mac, at this company or another, clones the repo and runs `scripts/setup.sh` (installs uv's Python and the dependencies, checks for Ollama and
Tesseract, offers to pull the model: **9 GB**, so the script states the size and asks first), then `uv run po-dashboard serve`
(the made-up sample documents come from `evals/golden/generate.py`). Then they connect the mailbox (§7). *For the client's pilot and
server this is replaced by the container install of §18.* The laptops install nothing, and each trusts the certificate once (§11). The model
needs about 9 GB of memory; on a smaller machine the model name can be changed in settings, with lower accuracy.
A clean-machine rehearsal is a Phase 7 task (NFR-07).

## 13. Testing

| Layer | What | Where |
|---|---|---|
| Unit | status engine, rules engine, validator, date and quantity parsing | `tests/test_*.py`, one file per area (`test_status.py`, `test_validate.py`, ...) |
| API and pages | accept, reject, close by hand, snooze, CSV export; every state transition | `tests/test_*_web.py`, `test_review.py`, `test_accept.py`, ... |
| Pipeline | the folder mail source into the ledger with a **stub model**, so it is fast and repeatable | `tests/test_pipeline.py` |
| Security | hostile attachments, planted instructions with a stub that obeys them, read-only mail (a test fails if any send, move or delete call exists), secrets absent from logs | `tests/test_hostile.py`, `tests/test_planted.py`, `tests/test_mail_readonly.py`, `tests/test_gate.py` |
| Golden set | the synthetic documents scored against the real model, field by field | `evals/` |
| Browser | main flows with Playwright in real Chrome (the planned accessibility check is not built yet) | `scripts/browser_evidence.py` |
| Soak | 24 hours with a restart in the middle, no message missed or repeated (T-6): on the pilot PC (GL-5, after the client visit); the install and its checks are rehearsed first on the Mac | `scripts/pilot_dry_run.sh` |
| By hand | the test record ([test_record.toml](../test-evidence/test_record.toml)): test cases, defects and the user sign-off, with a workbook for each test cycle (PD-1.13) | `test-evidence/` |

The golden set is generated by a seeded script, so each document has a known answer file next to it (DEC-49): US
English only, a broad mix of formats, the hard cases (quoted threads, the vendor's own numbers, part numbers without
line numbers, charges printed as lines, a duplicate, a revised acknowledgement that slips a date) and documents with
planted instructions. What "correct" means, field by field, and how T-1 to T-5 are worked out is in
[SCORING.md](SCORING.md). A change that lowers its score needs a reason.

## 14. Folder layout

```
po-dashboard/
  src/po_dashboard/
    config.py cli.py web.py            settings, the command line, the app itself
    auth/        passwords, sessions, TOTP, sealing, the default-deny gate
    api/ pages/ templates/ static/     web layer
    mail/        MailSource, graph.py, gmail.py, folder.py
    intake/      store, dedupe, text extraction
    extraction/  prompts.py (versioned), schema.py, extractor.py
    validation/  validator.py
    ledger/      status.py, accept.py (the tables are in db/ledger.py)
    rules/       alerts.py (the rules engine, PD-5.1; the thresholds are ledger/thresholds.py, drafts ledger/drafts.py)
    models/      llm.py (the only module that calls Ollama)
    scheduler/   scanner loop
    db/ ops/     migrations, backup, health
  tests/ evals/ scripts/ docs/ test-evidence/
```

## 15. Risks

| ID | Risk | Mitigation |
|---|---|---|
| RISK-01 | The model misreads a document and a person accepts it | Validator flags, source shown beside fields, golden set, human accept (DEC-08) |
| RISK-02 | Planted instructions in a vendor email | DEC-09: fencing, validation, no model-driven actions, a person accepts; DEC-73: never filed out of sight, and no PO from outside the company. Tested with a stub that obeys (PD-4.6) |
| RISK-03 | The 14b model is too slow or too big for the office Mac | Model is a setting; 16 GB is the practical minimum; target of 2 minutes per document (NFR-11) |
| RISK-04 | Mailbox permission is broader than intended | Read-only permission on each connected mailbox only, by the method PD-6.0 settles; a Phase 6 check that other mailboxes are refused |
| RISK-05 | The office Mac sleeps and scans stop | Set not to sleep, catch-up on wake, health banner, `scan_stale` |
| RISK-06 | Gmail test behaviour differs from the company's mail system, and the switch is more than a setting | `MailSource` interface and the shared contract tests; re-run the golden set on the real system in Phase 6; confirm the system early (OPEN-14) so the provider and the admin's part are not left to the week of the demo |
| RISK-07 | Real vendor data reaches Git | `.gitignore`, a pre-commit check for mail, documents, spreadsheets, databases and keys outside `tests/data/`, tested against real staged files, and the rule in CLAUDE.md. The hook only exists after `scripts/setup.sh`, and `--no-verify` skips it, so PD-7.3 scans the repository as well |
| RISK-08 | Vendors send in formats the golden set does not cover | Add each new real format to the golden set (with the owner's confirmation) |
| RISK-09 | Someone with the office Mac's account reads the database, stored emails and mailbox tokens, bypassing sign-in | DEC-27: few people have that password, FileVault, owner-only files. The data is company-wide anyway (DEC-29) |
| RISK-10 | The Keychain shows a permission prompt after Python is updated, with nobody at the Mac to answer it | Sign-in refuses with a clear message and the scanner is unaffected. Check this for real in PD-6.4 |
| RISK-11 | The office Mac restarts or loses power. Scans stop and laptops cannot reach the app, until someone logs in at that Mac | Runbook (OPERATIONS §3), catch-up scan, a Mac on a battery backup. Laptops see a plain connection error, because the app is down. Check for real in PD-6.4 |
| RISK-12 | The office network blocks laptop-to-laptop traffic or `.local` names (Wi-Fi isolation, separate networks), or a guest network can reach the app | Test on the real network in PD-6.3a; a fixed address as fallback; ask the company's admin about guest Wi-Fi |
| RISK-13 | There is no always-on Mac after all (the owner: "hoping") | Revisit DEC-28. Only where the app runs changes; a copy on each laptop would lose the shared view |
| RISK-14 | Apple removes `sandbox-exec` (deprecated for years, still shipped), or a parser has a flaw the sandbox does not cover | Documents are still read in a separate process with time and memory limits, and the log says the sandbox is missing; a test fails on any Mac without it. Keep pypdf, Pillow, openpyxl, python-docx and lxml current (CI) |
| RISK-15 | A burst of hostile documents, each held to the 10-minute limit, delays new mail by hours | At most 25 documents per scan; each refused document is not tried again. Lower `DOCUMENT_SECONDS` if real scans are always short |
| RISK-16 | The uploaded QuickBooks sales export is partial or out of date, and an order looks unbilled when it is not | "Not found" is only a status; "possibly unbilled" needs 30 days and an uploaded period that covers them (DEC-59); every upload states its period |
| RISK-17 | An invoice is edited in QuickBooks after it was imported, and the app keeps the old figures | Each upload compares every invoice with what was accepted; a change waits for a person, with old and new side by side (DEC-58) |
| RISK-18 | The assistant (§17) states something the records do not support, and a person acts on it | Answers built from backend results by templates; model wording checked against the evidence; "insufficient information" preferred; sources on every answer (DEC-69) |
| RISK-19 | Questions and document extraction compete for the one model, and both become slow | Rules and templates before the model; one model call at a time, questions first; a short waiting list (DEC-68) |
| RISK-20 | LangChain's tracing client sends prompts, which hold business data, to a cloud service when an environment variable turns it on | The assistant refuses to start with tracing variables set and turns tracing off itself; a test runs the whole graph with every outside connection refused (DEC-65) |
| RISK-21 | Text planted in an email or a question steers an answer or a draft | Fenced as data; the model has no tools; every figure and identifier is checked against the evidence; a person reviews every draft and nothing is sent (DEC-09, DEC-69) |

## 16. Customer orders and invoice reconciliation (Phase 8, DEC-56 to DEC-59)

A second workflow, apart from purchasing. Customers send POs to RaceSpec; RaceSpec invoices them in QuickBooks Desktop;
a person uploads a QuickBooks export; the app matches the two and lists where they disagree. The code lives in
`src/po_dashboard/customers/` (customers, customer POs, revisions, intake) and `src/po_dashboard/quickbooks/` (`importers/`,
`snapshots/`, `reconciliation/`: DEC-60), the pages in `pages/customers*.py`, the tables in `db/customers.py`. It shares only
sign-in, the audit trail, the upload reader (`ledger/sheets.py`), the exact number types, the file store and the new
`setting` table. Nothing in purchasing reads or writes these tables.

### 16.1 Tables (built in PD-8.1, migration 0010)

| Table | Holds |
|---|---|
| `customer` | name (unique, case ignored), contact name and email, notes, active, version (DEC-52) |
| `customer_name` | customer_id, name as QuickBooks writes it in an export (unique, case and spacing ignored): how an export finds its customer, exactly |
| `customer_domain` | customer_id, email domain (unique): how the email reader will find a customer (PD-8.8). A domain may also be a vendor's; the document type then decides |
| `customer_po` | customer_id, po_number (the customer's), revision (0 is the original), state (pending, active, superseded, rejected, closed, cancelled), po_date, currency, stated_total (as written, may be empty), source (manual, import, document), source_document_id, import file id, created_by, approved_by and at, close reason, version. Unique per customer, `po_key` (the number as letters and digits only, lower case, so `CP-100` and `cp 100` are one) and revision |
| `customer_po_line` | customer_po_id, line_no, item, description, qty, unit, unit_price, stated_amount (as written, may be empty) |
| `customer_po_intake` | the structured data that came in, its source, why it waits (no customer found), state (waiting, done, rejected): the review list for POs whose customer is unknown |
| `sales_import` | who and when, file name (display only), file hash and stored path, the mapping used, the period it covers, counts per outcome |
| `sales_import_row` | import_id, row number, the cells as read (JSON), outcome (invoice line, heading or total skipped, not usable, with a reason) |
| `sales_invoice` | kind (invoice, credit_memo), invoice_number, customer_id (empty until the export's name is mapped), the name as exported, invoice_date, currency, total, po_reference (as exported), qb_reference, level (line or invoice), state (accepted, needs_review), version. Unique per kind and number (case ignored) |
| `sales_invoice_observation` | invoice_id, import_id, a fingerprint of the content, the content as read, outcome (first, same, changed, conflicting): every time an upload showed this invoice |
| `sales_invoice_line` | invoice_id, position, item, description, qty, unit_price, amount, kind (goods, freight, tax, discount, other) |
| `allocation` | customer_po_id, customer_po_line_id (empty for an invoice-level match), sales_invoice_id, sales_invoice_line_id (empty likewise), qty, amount, basis (exact rule, or a person), state (proposed, confirmed, rejected), who, when, reason, version |
| `reconciliation_event` | customer_po_id, when, status before and after, the exceptions then, what caused it (an upload, a person, a revision): the history on the detail page |
| `setting` | key, value: tolerances, the unbilled days, charge item names, the default currency (also DEC-55's QuickBooks charge rows) |

### 16.2 Customer POs in (DEC-57)

One service, `customers/intake.py`, takes structured PO data (customer, number, date, currency, stated total, lines)
from every source: the form, a file, and later the email reader. It checks the customer, currency, quantities and prices
with the purchasing rules (exact decimals, nothing rounded), then: a new number for that customer is created active; the
same number with the same terms is skipped as a copy; the same number with different terms is stored as the next
revision, **pending**, and changes nothing until a person approves it. A PO whose customer cannot be found (no explicit
choice, no exact QuickBooks name, no known email domain) waits in `customer_po_intake` for a person to pick or create the
customer. The CSV and Excel import reads its file with `ledger/sheets.py`, shows a preview, and calls the same service for
each PO once the person confirms.

### 16.3 Sales invoices in (DEC-58)

Code (built in PD-8.3): `quickbooks/importers/mapping.py` (column names, aliases, the two presets, saved mappings kept as
`setting` rows named `sales_mapping.<name>`), `quickbooks/importers/sales.py` (the reader: header row below title rows,
headings, totals, invoice or credit memo, goods or charge, repeats and conflicts) and `quickbooks/snapshots/imports.py`
(the plan, the sightings, keeping an upload, and linking unknown customer names). Behaviour choices are DEC-61. The
pages are `pages/sales_invoices.py` (`/sales-invoices`: the list and upload history, the upload with its mapping preview,
one invoice, one upload with every row and the original file, and the unknown names).

Upload, map, preview, apply. The upload reader refuses what it refuses for every upload (size, zip bombs, macros, entity
tricks). The mapping profile names which column holds what; the preview names every required field that is missing,
every row that cannot be used and why, which invoices are new, unchanged, changed or conflicting, and which customer
names the app does not know. Apply writes, in one transaction, the upload, its rows, each invoice's observation, new
invoices and their lines. A changed or conflicting invoice is marked needs review and keeps its accepted content until a
person chooses. The file goes to the file store under its hash; the same file again is recognised and adds nothing.

### 16.4 Matching (DEC-59, DEC-60)

`quickbooks/reconciliation/` is plain code with no model, working on normalised records (dataclasses built from the tables),
never on QuickBooks column names. It runs after every upload, PO change, revision approval and
person's decision, and is a function of the data: the same data always gives the same result. Order of evidence:
customer (exact name), QuickBooks reference, PO reference (exact, per customer, possibly a list), then lines by exactly
equal item, then quantities, prices and currency. Decisions by people are kept and never undone by a re-run; automatic
matches are worked out again each time. Anything with two candidates, or none, waits for a person with suggestions.

Code (built in PD-8.4, DEC-62): `quickbooks/reconciliation/engine.py` (`reconcile(book)`: plain records in, each PO's
status, figures and exceptions out; no database, no clock), `store.py` (`load` builds the book from the tables, `run`
keeps the app's own allocations and the history, `current` works today's view out for a page) and `decisions.py` (a
person's link, rejection and withdrawal, each audited). The pages that change customer POs or invoices call `run` before
they commit; the screens for the results are §16.6.

### 16.5 Status and exceptions (DEC-59)

The status of a customer PO is computed from its active revision and its allocations, never typed. Exceptions carry a
level: a **confirmed discrepancy** rests on line evidence on both sides; a **preliminary alert** rests on missing data,
invoice-level figures only, or an unconfirmed match. "No invoice in the uploaded files" becomes "possibly unbilled" only
after the set number of days, and only when the uploaded periods cover them. Credit memos and charges are listed apart and
never change billed quantities.

### 16.6 Screens (built in PD-8.5, DEC-63)

**Customer orders** in the top bar, for everyone signed in (DEC-56). Code: `pages/customer_orders.py`, `pages/sales_invoices.py`
and `quickbooks/reconciliation/views.py`, which only reads `store.current` and writes nothing.

- **The order list** (`/customer-orders`): customer, PO number, date, currency, ordered, invoiced, apparent remaining, status,
  the latest upload that showed one of its invoices; filters (search, customer, state, reconciliation status), sorting,
  paging, and a CSV download (`/customer-orders/export.csv`, same filters, every text cell through `safe_cell`).
- **The order page**: the figures (ordered, invoiced, remaining, credits, charges, net), the exceptions, the lines with
  invoiced and remaining quantity, the invoices counted and whether the rules or a person matched them, the decisions by
  people with Withdraw, the forms to link an invoice (or a line to a line), reject one, and close, cancel or reopen the
  order, the history, and the revisions with Approve and Reject.
- **The exception queue** (`/customer-orders/exceptions`): every exception with its level, filtered by customer, type, level,
  order status and date.
- **Sales invoices**: the invoice page shows where it is counted, its exceptions, a form to settle a review (keep the
  accepted figures, or use one upload's figures) and a form to say which order it belongs to or does not; the list, the
  uploads and the unknown names are as PD-8.3 built them.
- **Customers**: as PD-8.2.

Every action is a form post with the security token, answered with a redirect, and written to the audit trail with before
and after; an override, a rejection, a review and a close or cancel need a reason. Each re-runs the reconciliation.

### 16.7 Customer POs from email (PD-8.8, after Phase 4)

Customer POs arrive in the purchasing mailbox (DEC-56), next to vendor mail and the company's own POs. Reading them needs
a new document type, `customer_purchase_order`, a new prompt version and golden-set cases, with the sender's domain found
in `customer_domain`. A person accepts it on the Review screen like any document (DEC-08), and Accept calls the intake
service of §16.2. Until then customer POs come in by hand or by file.

## 17. Assistant: questions about the records (Phase 9, approved)

*Proposed 2026-11-12 from the owner's brief; approved by the owner on 2026-11-13. Stage 1 (PD-9.1 to PD-9.6) is built
and was reviewed by the owner at PD-9.7 (2026-11-13): DEC-64 to DEC-69 are Decided, OPEN-29 and OPEN-31 are answered, and
retrieval over email text is PO Dashboard 2.0 (DEC-74). Stage 2 (§17.6, §17.8) is built after Phase 5, before PD-4.7
(owner, 2026-11-16); its design is DEC-77.*

A chat in which a signed-in person asks about the app's records in their own words ("Why is PO-1005 flagged?",
"Summarise the overdue supplier orders", "Draft a note asking the vendor for an update") and gets an answer that names
its sources. **The assistant reads and explains; it never decides or changes anything.** Statuses, flags, matching and
exceptions stay with the code that works them out today (§5, §16.4). The assistant calls that code and puts its results
into words. Nothing is sent: a draft is text for a person to copy (DEC-07, DEC-40).

### 17.1 What it reuses (the impact assessment)

The assistant adds no table, no matching, no status rule and no document reading. Every fact comes from a read function
that a page already uses.

| The assistant needs | Existing code it calls | Today |
|---|---|---|
| A PO's status, its lines, expected dates, lateness | `ledger/status.py` (`line_states`, `po_states`), `ledger/expected.py`, `ledger/listing.list_orders` | Built (Phase 1) |
| What is flagged and why (late, no acknowledgement, slipped, original PO needs updating), and the counts | `ledger/reports.py` (`open_items`, `counts`, `attention`) | Built |
| A PO's history: acknowledgements, shipments, invoices, promised-date slips, warnings | `ledger/events.py` (`entries`, `line_timeline`, `promised_history`, `line_warnings`) | Built |
| Vendors | `ledger/vendors.py` (`search_vendors`, `vendor_for_name`, `po_counts`) | Built |
| Customers, customer POs, revisions and their differences | `customers/listing.py` (`order_rows`, `lines_of`, `revisions_of`, `differences`) | Built (Phase 8) |
| Reconciliation status, figures, and exceptions with their level | `quickbooks/reconciliation/store.current` (reads only; never `run`, which writes), `views.order_rows`, `views.queue` | Built |
| QuickBooks uploads, the periods they cover, the latest one | `sales_import`, `views.last_uploads`, the engine's `covers` and `first_gap` | Built |
| Email and attachment text | `source_message` and `source_document`, as the text step stored it (DEC-51) | Built; nothing has been read by the model yet (Phase 4) |
| What kind of document an email is | The extractor's `doc_type` (`extraction/schema.DOC_TYPES`, plus `customer_purchase_order` in PD-8.8) and the review state in `extraction` | Queue built; answers from PD-4.1 on. **The assistant never classifies mail itself** |
| Alerts with Contacted, Snooze and Dismiss | `rules/alerts.py`, the `alert` table and `ledger/followups` (§8, Phase 5) | Built (Phase 5). Stage 2 reads the stored alerts for "alerts" and "follow-ups" on the purchasing side (DEC-77 (4)); "preliminary" and "confirmed" stay the reconciliation's |
| A drafted follow-up | `ledger/drafts.py` (PD-5.3, DEC-40) | Built (fixed templates, OPEN-29 (a)). DRAFT uses it |
| Vendor performance | `ledger/performance.py` (PD-9.9) | Defined (OPEN-31, counted as DEC-77 (2)): on-time share and average days late against the first promised date, business days to acknowledge, slips per PO (times a PO's promised dates moved later), short shipments; all time; shown on each vendor's page too |
| Model calls | `models/llm.py` | `extract` only; gains one structured call (PD-9.2) |
| Who is asking, and their role | `auth/` (`AppUser.role`: admin or buyer) | Built |

**Gaps that are not the assistant's job:** Phase 4 (until it is built there are no extracted documents to ask about,
only stored text), Phase 5 (alerts and drafts) and a vendor-performance measure. The assistant reports these as "not
available yet" and never works them out itself.

### 17.2 The flow

The reference check comes before classification, so a question such as "what about its invoice?" is classified once,
after "its" has been resolved, instead of twice.

```mermaid
flowchart LR
  Q[Question] --> X{Refers to an<br/>earlier answer?}
  X -->|yes| W[Rewrite<br/>code first, model if unsure]
  X -->|no| C
  W --> C{Classify<br/>rules first, model if unsure}
  C -->|ASK| A[Read records<br/>fixed functions]
  C -->|SUMMARIZE| S[Read results<br/>fixed functions]
  C -->|DRAFT| D[Read records,<br/>check what a draft needs]
  C -->|CLARIFY| K[Ask one question]
  C -->|UNSUPPORTED| U[Say what it cannot do]
  A & S & D --> E{Evidence check}
  E -->|enough| G[Answer: a template,<br/>or model words checked]
  E -->|not enough| N[Insufficient information,<br/>naming what is missing]
  G & N & K & U --> F[Answer with sources]
```

### 17.3 Stage 1: the foundation, built standalone

Code in `src/po_dashboard/assistant/`, with no route, no page and no live database:

- `contracts.py` (built, PD-9.1): Pydantic models for the turn (the question, and the records earlier answers cited), the
  rewrite (DEC-67), the classification (DEC-66), each workflow's request and result, the answer (text, sources, limits,
  the level of each finding) and the trace (the steps that ran, each model call with its seconds and tokens, never the
  prompt or the reply). The model's two replies have shapes of their own (`ModelClassification`, `ModelRewrite`) that
  hold no confidence, reasons or sources and drop any key they do not know; every other shape refuses an unknown field
  and cannot be changed once made.
- `backend.py` (built, PD-9.1): the read-only interface the workflows call, one method per kind of question (`as_of`,
  `po_status`, `open_items` by the Open items page's choices and a vendor, `customer_orders` by number or customer,
  `exceptions` by level, customer or customer PO, and `uploads` with the days they cover and the first gap). A record is
  found only by an equal key, compared as the app compares it (DEC-57). The rows hold the report's facts, and their
  words (flags, next step, status, exception label) come from the same rules as the pages. The synthetic adapter answers
  from `tests/data/assistant/records.json` and refuses a fixture the live code could never produce. The live adapter
  (Stage 2) wraps the functions in §17.1 over a connection with `PRAGMA query_only = ON`.
- `workflows.py`, `answers.py`, `guards.py` and `graph.py` (built, PD-9.5): the read step (findings from the six read
  functions, each with its sources; a draft is the fixed template of `ledger/drafts`), the evidence check and the
  answer's words, the refusal to start when a LangChain tracing variable is set, and the LangGraph `StateGraph` that
  runs the steps in order. Its state holds only JSON values: LangGraph's saver warns about any other type it has to
  store. A part is read, refused in words or asked back; any question back stops the rest. A DRAFT that names no record
  after an ASK in the same question is about the ASK's records. Admin-only words are refused for a buyer.
- `classify.py`, `rewrite.py` (built, PD-9.3 and PD-9.4), `graph.py` (LangGraph, DEC-65), and the prompts `prompts/intent_classification.md` and
  `prompts/query_rewriting.md`, versioned like the extraction prompt.
- `po-dashboard assistant ask "<question>" --synthetic`, to try it in Terminal.
- Tests with a stub model, and an evaluation set of synthetic questions in `evals/assistant/`.

Stage 1's workflows answer from the synthetic adapter with fixed templates. So routing, the evidence check and
"insufficient information" are tested end to end before any real data or model wording is involved.

### 17.4 Guards

- **Read-only by construction.** The assistant's tools are fixed read functions. There is no function that writes and
  no SQL made from text. The live adapter's connection is `query_only`, so a write fails in SQLite itself, and a test
  proves it. `store.run`, `ledger/events.record_*`, intake and every importer are out of reach: a test reads the
  package's imports.
- **No mail.** The DEC-07 test already covers every module. A draft's only address is the contact on the vendor or
  customer record (DEC-40 (3)).
- **Documents and questions are data.** Email text, notes and the person's own question are fenced in every prompt
  (DEC-09). The model has no tools: it returns JSON that plain code checks. An instruction planted in a document or a
  question can at most change words, and the words are checked against the evidence (DEC-69).
- **Roles.** Everyone signed in may ask (DEC-29). The audit trail, the people list and mailbox details are admin-only on
  the screens and stay admin-only here: a buyer who asks about them is told that only an admin can see them (OPEN-30).
- **Local only.** The model is the configured one, called through `models/llm.py`. LangChain's tracing is refused at
  start, and a test runs the whole graph with every network connection refused except to this Mac (DEC-65).
- **Nothing kept** in Stage 1: a conversation lives in memory for one session. Keeping conversations is OPEN-30.

### 17.5 Load and speed

The office Mac runs one model, shared with the extractor (Phase 4). These are estimates, not measurements: on the 14b
model a short classification call may take 10 to 30 seconds, a worded answer longer, and a minute or more while a
document is being read or the Mac is short of memory (PD-2.5 saw 3 tokens a second while it swapped). So:

- **Rules before the model.** Most questions name an identifier and use plain words ("why", "status", "summarise",
  "draft", "delete") that rules can classify. The model classifies only what the rules cannot decide.
- **Templates before the model.** An ASK or SUMMARIZE answer about structured records is the backend's result put into
  a template, with no model call. Model wording is for evidence that is text (Stage 2) and for drafts (OPEN-29).
- **One model call at a time** across the app, through a lock in `models/llm.py`. A question takes the next turn ahead of
  waiting documents; a document being read is not interrupted. At most 3 questions wait; a fourth is told the assistant
  is busy.
- **Measured.** Every call keeps its seconds and Ollama's token counts in the turn's trace.

### 17.6 Stage 2: the workflows (reviewed at PD-9.7; designed in DEC-77; built after Phase 5)

**ASK.** (1) Structured only (DEC-74): an identifier, a name on record or a filter goes to the fixed read function for
it, and the answer is that result in words, with a link to the record and, for a fact from an accepted document, to
the email it was accepted from (`source_document_id`, DEC-69). (2) A question about an email's wording ("what did the
vendor say about the delay?") is told that searching email text is not available yet, with those links, so a person
reads the email in one click. *(Was: retrieval over stored text, §17.7; parked for PO Dashboard 2.0.)* (3) The answer names each source (PO, line, document, or upload with its period), keeps
confirmed discrepancies apart from preliminary alerts (DEC-59), names the latest QuickBooks upload and the period the
uploads cover, and says plainly what is missing, stale or in conflict. A record a person accepted outranks document text;
a document that disagrees with an accepted record is reported as a disagreement, never as the answer.

**SUMMARIZE.** Over results the backend already works out: open items and their flags, reconciliation exceptions, a
customer's orders, a PO's history, upload coverage (`first_gap`), and later the Phase 5 alerts and vendor performance.
Counts and sums come from the backend, or from plain code over its rows, never from the model. A summary says whether it
covers everything or only what the uploads cover ("the QuickBooks uploads cover 08/01/2026 to 10/31/2026; orders after
that are not checked").

**DRAFT.** Finds the records, then checks what the draft needs (a contact email on the vendor record, the PO number,
the lines, the promised dates, the confirmed quantity) and says what is missing. Written from fixed templates filled by
plain code, no model (OPEN-29 (a), answered at PD-9.7). Marked DRAFT, editable, never sent, addressed only to the
contact on record. v1 kinds: a delivery follow-up, a missing acknowledgement, a slipped date and a quantity query (the
PD-5.3 templates), and a vendor invoice difference (new). Drafts to customers (a question about their PO, a sales
invoice difference) are PO Dashboard 2.0 (DEC-74).

### 17.7 Retrieval for text (parked: PO Dashboard 2.0, DEC-74)

*Not in v1. Kept as the starting point if 2.0 takes it up. At PD-9.7 (2026-11-13) Ollama 0.40.3 still had no rerank call,
and the embedding models' sizes were about 0.27 GB (`nomic-embed-text`), 0.6 GB (`qwen3-embedding:0.6b`) and 1.2 GB
(`bge-m3`), to be confirmed before any download.*

**How much text there is.** One purchasing mailbox: perhaps a few thousand messages and attachments a year, so tens of
thousands of chunks after a few years. That is small.

**No new server.** Keyword search with SQLite's own full-text index (FTS5, which ranks by BM25); vectors kept in a
SQLite table and compared by brute force, which takes milliseconds at this size (`sqlite-vec` if it grows); the two lists
joined by reciprocal-rank fusion; about 20 to 25 candidates; a reranker down to 5 to 10; then the evidence check.
Chunks are made once, when a document is read, never by reading a document again, and carry their document, message
and PO links. **Qdrant is not proposed:** it is a second server to run, back up and secure, for a data set SQLite
handles. The trial can reopen that.

**Embedding models to try** (open weights, run by Ollama, which is already installed, so no new runtime):
`nomic-embed-text` (about 0.3 GB), `qwen3-embedding:0.6b` (about 0.6 GB) and `bge-m3` (about 1.2 GB). Sizes and
licences to be confirmed before any download.

**Rerankers to try:** `bge-reranker-v2-m3` and `Qwen3-Reranker-0.6B`. Ollama had no rerank call to rely on when this was
written (check at PD-9.7), so a reranker needs another runtime: ONNX Runtime (tens of MB) rather than PyTorch (well over
1 GB). The trial first checks whether reranking beats the fused list alone; if it does not, there is no reranker.

**The trial**, on synthetic data only: questions written against the golden set's 100 documents, each with the chunks
that answer it. Measured: recall at 20 (does the candidate list hold the answer), nDCG at 10 and MRR after reranking,
seconds per question, and memory beside the 14b model. The 20 to 25 and 5 to 10 are starting points the trial may change.

### 17.8 Joining the app (Stage 2)

A page `/assistant` behind the sign-in gate: a form post with the security token, answered in place by HTMX (DEC-45),
each source a link to its existing page, and one audit row per question (who, when, the intents, which records were
read). Nothing is joined until Stage 1 has been reviewed and Stage 2 approved.

*As designed at PD-9.8.0 (DEC-77 (7)):* "Assistant" in the top bar for everyone signed in. The answer goes to the top
of the list; a post without HTMX gets a redirect, so Reload never asks again. The server keeps the session's last 10
answers and the records they cited in memory (never on disk; gone at sign-out or restart). The live records come
through `assistant/live.py`, whose engine sets `PRAGMA query_only = ON` on every connection. The audit row
(`assistant.ask`) holds the intents, the kinds of answer and the records cited, never the question's words.

### 17.9 Security review of Stage 2 (PD-9.13, on Opus, 2026-11-16)

Before the page is used. What was checked, how, and what was found.

| Area | How it holds | Evidence |
|---|---|---|
| **No write path** | The live adapter's engine sets `PRAGMA query_only = ON` on every connection, so SQLite itself refuses a write from any code; the adapter takes only `current` from the reconciliation store, never `run`; no SQL is made from text; the read interface has only read methods. The page's one write is its audit row, through the app's own session. | TC-AS-13 (five kinds of write and an ORM write fail as `readonly`; the import guards) |
| **Instructions planted in records** | Record text (vendor and customer names, items, notes, a contact's name) reaches the person only through templates, escaped; reaches a draft only through `_one_line`, so it cannot add a header or a line; reaches the model only in the rewrite step, fenced as RECORDS (DEC-09), and the model's rewrite must add no identifier, figure or change word. Names on record are matched with `re.escape`, never as patterns. No record text and no model text decides what is read: the read functions take identifiers and fixed words. | TC-AS-16 (a contact name holding a script tag is shown as text), TC-AS-14 (a planted Bcc line stays on one line), the Stage 1 planted cases (Q072 to Q075) |
| **Roles** | Everyone signed in may ask (DEC-29). The audit trail, the people list and mailbox details have no read method at all; a question naming them is refused by the rules (since PD-9.12, with no model call), "only an admin can see" for a buyer. Every link an answer gives is to a page a buyer can already open. | TC-AS-16, Q076 to Q079, Q049 |
| **The page** | Behind the sign-in gate; the post needs the security token (the gate checks the form field or HTMX's header) and the Origin; a refused question writes nothing; answers are kept in memory for the sign-in only. | TC-AS-16, TC-AS-15 |
| **No outside connection** | The model is reached only through `models/llm.py` at 127.0.0.1; tracing is refused at start; a run of the evaluation set and a run on live records with every socket refused attempt no connection. | TC-AS-10, TC-AS-13 |
| **Load** | A question is 1,000 characters at most; one model call at a time and at most 3 waiting, then "busy" (DEC-68); each sign-in keeps 10 answers and at most 200 sign-ins are held; each question's LangGraph thread is deleted once answered. | TC-AS-04, TC-AS-16 |

**Found and fixed (DEF-029).** The first version kept each conversation under the sign-in's row number. Sign-out deletes
that row, and SQLite gives the next sign-in the same number when it was the newest, so the next person to sign in could
have seen the last person's answers. Conversations are now kept under a digest of the sign-in's own random token and
dropped at sign-out; a test signs out an admin, signs in a buyer with the same number, and finds nothing.

**Noted, not changed.** (1) A vendor or customer whose name is a common word ("Global") is found by name in any question
that uses the word: a wrong but harmless reading, since an admin chooses the names. (2) "Read as:" shows the model's
rewrite of a question that refers back; the checks keep it to the question's own records and figures, but its wording is
the model's. (3) No per-person limit on questions besides the model's queue: the app is on one office Mac behind the
sign-in (the engineering review's rate-limiting item). (4) The timed run on the 14b model is the owner's overnight run.

### 17.10 Fixed replies for everyday chat (PD-9.15, DEC-79; designed on Opus, 2026-11-23)

The owner's brief (2026-11-23): greetings, thanks, goodbyes, questions about the assistant itself and short replies
are answered by the app's own code from a catalog of fixed replies, with no model call, in a friendly tone; a real
question beside them still runs. PD-9.14's greeting rule becomes the first part of this catalog.

**Where it sits.** First in the flow of §17.2, before the reference check, because many of these replies lean on a
word ("that's wrong", "that's helpful") that would otherwise send them to the rewrite step and the model.

```mermaid
flowchart LR
  Q[Message] --> V{Empty or<br/>too long?}
  V -->|yes| R[Refused, as now]
  V -->|no| P{Waiting for<br/>a PO number?}
  P -->|the whole message is<br/>one PO on record| A[The waiting question,<br/>asked again with that PO]
  P -->|no| S[Split into sentences]
  S --> C{Each sentence<br/>wholly a catalog phrase?}
  C -->|all of them| F[The last one's fixed reply<br/>no records, no model]
  C -->|some| D[Drop those; the rest<br/>goes on as in 17.2]
  C -->|none| D
```

**Matching.** A sentence matches only when the whole of it, after normalising, is one of the catalog's phrases: Unicode
NFKC, case folded, curly quotes made straight, apostrophes removed ("whats up" = "what's up"), spaces collapsed, and
punctuation, emoji and repeated marks at either end removed ("Hello!!!", " hi ", "HI" are all "hi"). No substring
search, no first-word test, no fuzzy matching: an abbreviation ("thx", "how r u", "hii") matches because it is listed.
Sentences are split as the classifier splits them now, on `?`, `!`, `;`, a full stop before a capital, and a new line,
never on a comma, so "Thank you, but the reconciliation is incorrect." and "Okay, now show me PO 4567." are one sentence
each, match nothing, and go through the rules as before. A catalog sentence beside a real question is dropped, so it
adds no part and no question back (DEC-66). A message that is all catalog sentences gets the last one's reply ("Hello,
how are you?" gets the how-are-you reply; "Thanks, bye!" gets the goodbye).

**The catalog** is a data file beside the code, `assistant/replies.toml` (read with Python's own `tomllib`, so no new
dependency): one entry per reply, with its id, its group, its phrases and its reply. Adding a phrase or changing a reply
changes only that file. Each reply is a fixed string: no variations, nothing filled in from records, so a reply can
never state a PO's status, and the tests can name every reply. The words reflect what the assistant really does
(below); a test checks that no reply names a page that does not exist.

**No yes/no state (owner, 2026-11-23).** The assistant asks no question whose yes or no would change what it does next.
The only yes/no questions in the catalog are "anything else?" questions, so a lone "Yes" and a lone "No" have one reply
each that fits after any of them. The one thing it remembers between messages is a question waiting for its PO: after
it answers "Which PO?" (a CLARIFY part, no record named, purchasing or customer side), a next message that is only an
identifier ("5001", "PO-AS-1", "CP-1001") is looked up on the live records, exactly, after the same normalising as a PO
number elsewhere; if exactly one PO or customer PO has it, the waiting question is asked again with that record, and
nothing is guessed (DEC-09). None on record: "No PO on record has the number 5001. Which PO did you mean?", still
waiting. Two (a PO and a customer PO with the same number): "Is 5001 a PO to a vendor or a customer PO?", still
waiting. Any other message clears the wait and is read as a new question. The wait lives in the page's conversation, in
memory only, under the sign-in's digest (§17.9), like the rest of the conversation; the Terminal command has no wait.

**Start over and cancel.** "Start over" clears what the conversation remembers (the records "it" refers back to, and a
waiting question); the answers already on the page stay until sign-out. "Cancel" clears a waiting question; there is
never a running operation to cancel, since the assistant only reads.

**Recorded.** The audit row already holds the intents and the number of model calls; a fixed reply adds the intent
`chat` and the reply's id (a fixed code, never the words), so "answered without the model" is a count of the rows with
no model call. Nothing new is logged and nothing leaves the Mac (DEC-01).

**What changes in the code.** `contracts.py`: an intent `chat` (never one the model may choose) and the part's reply
id; the reason `greeting` becomes `catalog`. `classify.py`: the catalog check replaces `GREETING`. `answers.py`: the
reply's text. `pages/assistant.py`: the waiting question and the empty-message words. Nothing in `extraction/`,
`models/llm.py`, the read functions or the rules engine changes.

#### The replies (approved by the owner, 2026-11-24; the brief's tone)

*Built in PD-9.15 (2026-11-24): `assistant/replies.toml` (46 entries: the 45 below and Hello again) and `assistant/replies.py`.
Added at build, so that nothing the earlier greeting rule (PD-9.14) answered went to the model: "good day", "hi/hello/hey
all" and "hi/hello/hey everyone" (GREETING), "how are you doing today" (HOW_ARE_YOU), "thank you very much" and "thanks
so much" (THANKS). A comma may join phrases ("Hello, how are you?", "Thanks, bye!"): the sentence matches only when every
piece is a phrase, and the last one's reply is given. The catalog step is the graph's first, before the reference check;
the page holds the one remembered wait and the last reply's id; the model can never choose the intent `chat`.*

Changed from the brief only where the brief's words would claim something the app does not do, or ask a yes/no
question that changes what happens next; each change is marked ✎.

**Opening**

| Id | Phrases | Reply |
|---|---|---|
| GREETING | hi, hello, hey, hiya, howdy, greetings, hi there, hello there, hey there, hii, heyy, good day, hi all, hello all, hey all, hi everyone, hello everyone, hey everyone | Hello! How can I help with your purchase orders today? Do you have a PO number to share? |
| GREETING_AGAIN | (any greeting, when the conversation's last reply was a greeting) | Hello again! What would you like to check? |
| GOOD_MORNING | good morning, morning, morning there, morning all | Good morning! What purchase order can I help you with today? |
| GOOD_AFTERNOON | good afternoon, afternoon | Good afternoon! How can I assist with your purchase orders? |
| GOOD_EVENING | good evening, evening | Good evening! Is there a purchase order you'd like to review? |
| HOW_ARE_YOU | how are you, how are you doing, how are you today, how are you doing today, how have you been, how r u, how are u | I'm doing well, thank you! How can I help with your purchase orders today? |
| HOW_IS_IT_GOING | hows it going, how are things, everything good, how goes it | All good here, thanks! What can I help you with? |
| WHATS_UP | whats up, sup, whats happening, wassup | I'm ready to help! Do you have a PO number you'd like me to check? |
| NICE_TO_MEET | nice to meet you, pleased to meet you | Nice to meet you too! How can I assist you? |
| WELCOME_BACK | im back, hello again, hi again, im here again, back again | Welcome back! What would you like to work on? |
| CHECK_IN | are you there, anyone there, can you hear me, you there | Yes, I'm here and ready to help with your purchase orders. |

**Politeness and feedback**

| Id | Phrases | Reply |
|---|---|---|
| THANKS | thanks, thank you, thank you so much, thank you very much, thanks so much, thanks a lot, many thanks, thx, ty, cheers | You're welcome! Is there anything else I can help with? |
| APPRECIATION | appreciate it, much appreciated, thats helpful, that helps, very helpful | Glad I could help! Do you need anything else? |
| POSITIVE | great, awesome, perfect, excellent, wonderful, nice, cool, brilliant | Glad that helped! What would you like to do next? |
| ACKNOWLEDGED | ok, okay, k, got it, understood, alright, all right, sounds good, fine | Understood. Let me know what you'd like to check next. |
| NO_PROBLEM | no problem, no worries, its all good, all good | Great! Let me know if you need anything else. |
| APOLOGY | sorry, my apologies, excuse me, my bad | No problem. How can I help? |
| YOURE_WELCOME | youre welcome, my pleasure, anytime | Thank you! Let me know if there's anything else you need. |
| NEGATIVE ✎ | not helpful, thats wrong, thats not right, this isnt useful, wrong | Sorry that wasn't helpful. Could you clarify what you're trying to accomplish? I answer only from the records people have accepted, and each answer lists its sources, so a record that is wrong is corrected on its own page. |

**Ending**

| Id | Phrases | Reply |
|---|---|---|
| GOODBYE | bye, goodbye, bye bye, take care, cya | Goodbye! Feel free to return whenever you need assistance. |
| SEE_YOU | see you, see ya, see you later, talk later, talk to you later, catch you later | See you later! |
| GOOD_NIGHT | good night, goodnight, night | Good night! |
| GOOD_DAY | have a good day, have a great day, have a nice day | Thank you! Have a great day too. |
| END_CHAT | thats all, nothing else, im done, all done, thats everything | Understood. Let me know whenever you need assistance again. |

**The assistant itself**

| Id | Phrases | Reply |
|---|---|---|
| IDENTITY | who are you, whats your name, introduce yourself, what are you | I'm the PO Dashboard assistant, here to help you work with your purchase orders. |
| HUMAN_OR_AI ✎ | are you human, are you a robot, are you ai, are you real, are you a bot, is this a person | I'm a software assistant, not a human. Most questions are answered by fixed rules over the app's records; a language model running on this office's own computer helps only when the rules can't read a question. |
| PURPOSE ✎ | what do you do, why are you here, whats your purpose | I'm here to answer questions about your purchase orders, vendors and customer orders from the records in PO Dashboard, and to draft follow-up messages for you to send. |
| CAN_YOU_HELP ✎ | can you help me, can you help, i need help, could you assist me | Of course. Tell me a PO number, a vendor or a customer, and what you'd like to know. |
| CAPABILITIES ✎ | what can you do, what are your features, what do you support, what can you help with | I can tell you a PO's status, lines and dates, and why it is late or flagged; show a vendor's open orders and how the vendor performs; show a customer PO and how it matches its QuickBooks sales invoices; summarize what needs attention; and draft a follow-up message for you to send. I only read the records: I never change one or send an email. |

**Help and guidance**

| Id | Phrases | Reply |
|---|---|---|
| HELP ✎ | help, help me, i need assistance, assist me | I can help you get started. Tell me a PO number, a vendor or a customer, or ask "What can I ask?" for examples. |
| HOW_TO_START | how do i start, where do i begin, how should i proceed, where do i start | You can start by sharing a PO number or describing the purchase-order issue you want to investigate. |
| WHAT_TO_ASK ✎ | what can i ask, give me examples, suggest a question, examples, any examples | Try asking: "Why is PO 5001 late?", "What's open with Acme Supply?", "Show customer PO CP-1001", "What needs attention?" or "Draft a follow-up for PO 5001." |
| NEED_PO_NUMBER ✎ | do you need a po number, should i give you my po number, do you need the po number | A PO number helps me identify the purchase order you'd like to review. A vendor's or a customer's name works too. |
| NEED_INVOICE_NUMBER ✎ | can i give an invoice number, do you accept invoice numbers, can i use an invoice number | For a QuickBooks sales invoice, yes: ask about it by its number and I'll show the customer PO it's matched to. A vendor's invoice I find through its PO, so share the PO number for that. |
| REPEAT ✎ | repeat that, say that again, can you repeat, can you repeat that | Your earlier answers stay on this page, newest at the top. |
| CLARIFY_REQUEST | i dont understand, what do you mean, explain that again | Could you tell me which part needs clarification? |
| START_OVER | start over, restart, begin again, reset this chat, new chat | Let's start again. How can I help with your purchase orders? |
| CANCEL ✎ | cancel, never mind, nevermind, forget that, forget that request, forget it | Nothing is running, so there's nothing to cancel. Ask a new question whenever you're ready. |
| NO_MORE_HELP | no thanks, no thank you, not right now, thats it | Understood. I'm here if you need anything else. |

**Short replies (one reply each, whatever came before)**

| Id | Phrases | Reply |
|---|---|---|
| YES ✎ | yes, yep, yeah, sure, correct, definitely, yes please | Go ahead: tell me the PO number, or the vendor or customer, and what you'd like to know. |
| NO ✎ | no, nope, not really, nah, incorrect | Understood. I'm here if you need anything else. |
| UNSURE ✎ | maybe, not sure, i dont know, dunno, im not sure | No problem. You can ask about a PO, a vendor or a customer, or ask "What can I ask?" for examples. |
| MISSING_PO ✎ | i dont have the po number, i dont know the po number, no po number, i dont have a po number | That's fine. Ask about the vendor or the customer by name instead, for example "What's open with Acme Supply?", or find the PO on the Purchase orders page. |
| MISSING_INVOICE ✎ | i dont have the invoice number, i only have the po, i only have the po number | That's fine: share the PO number and I'll show its invoices with the rest of its record. |
| SOMETHING_ELSE ✎ | something else, another one, different po, another po | Sure. Which PO, vendor or customer? |
| CORRECTION ✎ | i meant something else, thats not what i meant | Sorry about that. Could you say what you meant, with the PO number, the vendor or the customer? |

**Checks on the message (the page, as now, with the brief's words)**

| Case | Reply |
|---|---|
| Empty or only spaces | Please enter a message or a PO number. |
| Over 1,000 characters | Keep the question to 1,000 characters. (as now) |
| Anything the catalog does not hold | The rules, then the model if they cannot decide, as now: an answer, a question back, or what it cannot do |
| A service error, the model stopped or busy | As now: the real error, never a made-up answer (DEF-031) |

## 18. Go-live: the pilot and production (DEC-97 to DEC-101; GL-1, approved by the owner 2026-12-02)

Sections 1 to 17 describe the app as built on the owner's Mac. This section is what changes so that it runs on the
client's Windows PC (the pilot) and later on a Linux server in the client's cloud account (production). The pipeline,
the review queue, the status rules and the screens do not change. Phase 10's own design (DEC-102 (1), (2), (4) to (6)
and DEC-92's sender rule) is PD-10.0's work, before GL-6: the pilot does not need it, because a person still accepts
every document.

### 18.1 The shape

```
Client's Windows 11 PC (on all the time)
└─ WSL2: a small Linux machine (Ubuntu), systemd on, the C: drive not mounted
   ├─ Tailscale: https://<pc>.<tailnet>.ts.net → 127.0.0.1:8000   (the client's tailnet only; never Funnel)
   ├─ Docker Engine
   │   ├─ app     host network, listens on 127.0.0.1:8000, the /data volume, secrets read-only
   │   └─ reader  no network, read-only, no data; a fresh process per document (§18.2)
   └─ /mnt/backup: the one OneDrive folder for backups, mounted on purpose (§18.7)
Outbound only: graph.microsoft.com, login.microsoftonline.com, api.anthropic.com, Tailscale's coordination server
```

Production is the same two containers on a Linux server in the client's account, with Caddy in front instead of
Tailscale and Microsoft Entra sign-in (GL-7).

- **One image, two commands.** The same container image runs `po-dashboard serve` (the app) and `po-dashboard reader`.
  The app is **exactly one process** (one uvicorn worker): the scanner, extractor, rules and backup loops live in it,
  as §11 already requires. The reader is not a second app process: it holds no database and runs no loop.
- **Docker Engine inside WSL**, not Docker Desktop: no licence question and one layer less.
- **Data on Linux's own disk.** `/data` is a Docker volume on WSL's disk, never on `/mnt/c`: SQLite's locking is not
  reliable on the Windows file share, and the C: drive stays out of reach.
- **WSL settings** (`/etc/wsl.conf`): `automount` off, so Linux cannot see C: and QuickBooks; `mountFsTab` on, with one
  line for the backup folder; `interop` off, so Linux cannot start Windows programs; `systemd` on.
- **The Windows side (security review, 2026-12-11).** WSL belongs to the Windows account that installed it, and that
  account can become root inside Linux (`wsl -u root`) with no password: it reaches the secrets and the data whatever
  Linux's own permissions say. So WSL belongs to a Windows account kept for the app only, not an administrator
  (OPERATIONS 17 C6), and the PC's disk is encrypted (C1). WSL also forwards Linux's `127.0.0.1` to Windows by default,
  which would let anyone at the PC open the app without Tailscale's Microsoft sign-in; that account's `.wslconfig` turns
  it off (`localhostForwarding=false`, set by `register-keep-wsl-task.ps1`, checked by `check-after-restart.ps1`).
- Logs go to Docker's log with a size limit and hold ids and counts, never document text (as now). The container's
  time zone is the client's.

### 18.2 Reading documents: the reader container (DEC-101 (1))

The macOS sandbox has no Linux twin that works inside a normal container: bubblewrap and nsjail need user namespaces,
which Docker's default seccomp profile blocks, and opening them up would loosen the app's own container. So the reader
gets a container of its own.

- **The container:** no network (`network_mode: none`), read-only root, no shared memory (`ipc: none`), no volume but a
  socket folder shared with the app, every capability dropped except the two that let it start a process as another
  user, `no-new-privileges`, 2 GB of memory, 64 processes.
- **Inside:** a small supervisor listens on the socket. For each document it starts today's
  `po_dashboard.intake.worker` as a fresh process under a second user, with the document on standard input and the
  kernel's own limits: 1.5 GiB of memory (Linux enforces it; macOS needed a watchdog), CPU time, open files, no file
  writes. It keeps the 10-minute limit and kills the whole process group afterwards. The worker and what it returns do
  not change.
- **What a hostile file can reach:** nothing. No network; no data volume, so no other originals, database or secrets;
  no writes; no shared memory with the next document; it cannot signal or trace the supervisor (another user). At worst
  it returns wrong text for its own document, which a hostile document can always do.
- **Fail closed, everywhere.** `read_isolated()` picks the reader: `sandbox-exec` on a Mac, the reader socket in a
  container profile. If neither is there, or the reader fails its self-check, it raises `ReaderUnavailable`: the
  document stays `stored` (read later, not lost) and the health banner says documents are waiting for the reader. The
  branch that warns and reads anyway goes.
- **Self-check.** When the app starts and at every health check, the reader proves its fence: a socket cannot be
  opened, `/data` does not exist, the root is read-only, and it runs as the second user. Anything else counts as no
  reader.
- **Carried over from the macOS review (2026-12-03, DEF-045 to DEF-049).** The supervisor reads at most the answer
  limit and stops the worker past it; it stops the worker's whole process group after every document, not only on a
  time-out; it reads one document at a time; the worker gets a cleared environment and needs no home folder; if
  Tesseract needs a scratch folder, each document gets its own empty one, removed afterwards, so nothing carries over
  to the next document. The app's self-check is a probe that tries each fence (network, data, writes), never the mere
  presence of a file.
- **Tested on Linux.** CI builds the image and runs the hostile-file tests (DEC-53's bombs) against the reader
  container, plus tests of the self-check and of the fail-closed path. The macOS tests stay on a macOS job.
- **Built (GL-4, 2026-12-03; TC-OPS-14),** with what running it in Docker changed:
  - `po-dashboard reader` (`intake/reader_service.py`) is root inside the container with only `SETUID` and `SETGID`,
    group `app`, so its socket (mode 0660, in a folder of mode 0750 owned by root and the app's group) is the app's to
    use; it answers only the app's user, which the kernel names (`SO_PEERCRED`). The worker user is 10003.
  - **A stop runs as the worker user** (DEF-051): root without `KILL` may not signal another user's process, so a
    small process started as the worker user signals all of that user's processes. No capability is added, and this
    also reaches a child that left its process group.
  - **An init in front** (`init: true`, DEF-052): as process 1 the supervisor would never reap a stopped scan's
    orphaned Tesseract; it now refuses to serve as process 1.
  - **The self-check**, run by the worker as its own user under its own limits: it is the worker user with no other
    group; no capability; every IPv4 and IPv6 route leads to loopback and a connection out fails (Docker Desktop's
    kernel shows down tunnel devices in every namespace, so interfaces alone do not tell); nothing is mounted at
    `/data` or `/run/secrets` and `/data` is empty; the socket folder cannot be listed; `/` and `/tmp` are mounted
    read-only and no file can be created in them (a no-writes limit alone still lets an empty file be made); the
    memory and no-writes limits are in place. The supervisor checks itself before serving; the app checks it before
    the first document and again after the reader could not be reached (without holding its lock: DEF-050).
  - Proved by `scripts/container_check.sh`, including that a reader with no init, with a network, that can see the
    data, or with a writable root serves nothing. The hostile-file tests in a Linux CI job are still to come.

### 18.3 Deployment profiles (DEC-101 (2))

`PO_DASHBOARD_PROFILE` is `local` (the default, today's rules), `pilot` or `production`. `Settings` checks the
profile's rules when it is built, and the app refuses to start on any mismatch, naming the setting.

| Rule | local (the owner's Mac) | pilot (the client's PC) | production (the client's server) |
|---|---|---|---|
| Listens on | 127.0.0.1 | 127.0.0.1, behind Tailscale on the same machine | 127.0.0.1, behind Caddy on the same machine |
| HTTPS and Secure cookie | off (loopback only) | required (Tailscale's certificate) | required (Caddy) |
| Host names it answers to | loopback | plus the PC's tailnet name | plus the public name |
| Sign-in | the app's | the app's, behind Tailscale's sign-in with the client's Microsoft accounts and their MFA | Entra with MFA checked in the token; one break-glass admin with a password and a 6-digit code, closed until opened on the server (§19.3) |
| Reader | the macOS sandbox | the reader container | the reader container |
| Secrets | Keychain | read-only files (§18.4) | read-only files |
| Mail | Gmail (test) or a folder | Graph, one mailbox (§18.5) | Graph, one mailbox |
| AI | Ollama on 127.0.0.1 | the approved provider (§18.6) | the approved provider |
| Backups | the manual command | nightly, encrypted, required (§18.7) | nightly, to a separate account, required |

The app never listens on a network address in any profile; whatever is in front of it on the same machine does the TLS
and the access control. That keeps `config.py`'s loopback rule true everywhere, and DEC-34's "no network without a
second factor" too: in the pilot the second factor is Microsoft's, at the tailnet. Forwarded headers are trusted from
127.0.0.1 only.

### 18.4 Secrets, off the Keychain

The `Secrets` protocol (`get`, `put`, `forget`, today in `mail/gmail_auth.py`) already keeps the store apart from its
users. It moves to its own module and gains `FileSecrets`: one file per secret in a read-only folder (`/run/secrets`),
owned by the app's user, mode 0400, on the PC's encrypted disk. `put` and `forget` refuse: in the pilot every secret is
fixed, set by the install script, which asks for it without echoing it (the owner or the client types it). No secret is
ever in an environment variable (they show in `docker inspect` and crash reports), the repo, the image, a log or the
database.

The pilot's secrets: the Graph app's certificate key, the Anthropic API key and the backup password. The tenant id, the
app id and the mailbox address are plain settings. Graph access tokens are held in memory and fetched again each hour.
**Built (GL-4, 2026-12-03):** `secrets_store.py`; the secret files are `anthropic-api-key`, `graph-certificate-pem` and
`graph-certificate-thumbprint` (the thumbprint is not secret, but it is kept beside its key so a renewed certificate
replaces both at once). The scanner takes its secrets from the store the profile calls for.

### 18.5 Mail: the Microsoft Graph connector (DEC-101 (4); was PD-6.1, 6.2, 6.8)

`GraphSource` implements `MailSource` beside `GmailSource`; nothing after it changes.

- **App-only access** (client credentials with a certificate, through Microsoft's MSAL library): no person's sign-in,
  so nothing lapses after 90 days. The Mailboxes screen shows the connection and its health instead of a Connect button.
- **Permission:** `Mail.Read` through Exchange Online RBAC for Applications, scoped to the purchasing mailbox only, and
  no tenant-wide `Mail.Read` grant in Entra (it would override the scope). The app holds no send, write or settings
  permission at all.
- **Calls:** the folder delta query on Inbox and Sent Items, ids only; each new message fetched whole as MIME
  (`/messages/{id}/$value`), so intake, storage and dedupe stay as they are. The delta link is the position in
  `scan_state`; if Graph refuses it, the scanner re-reads the last 14 days and relies on dedupe (§7). 429 and 503 wait
  for `Retry-After`. Every call is a GET to a constant address, with the mailbox address from settings, never from a
  message; the read-only test (DEC-07) is extended to check it. Every 5 minutes, as now; no change notifications (they
  need a public address).
- **The refusal test:** `po-dashboard mailbox check --other <address>` asks for a second mailbox's message list and must
  be refused. It is on the pre-deployment checklist, and is run again after any change to the client's Microsoft 365
  admin settings.
- **Built (GL-4, 2026-12-03):** `mail/graph.py` and `mail/graph_auth.py`; settings `PO_DASHBOARD_GRAPH_TENANT_ID` and
  `PO_DASHBOARD_GRAPH_CLIENT_ID` (letters, digits, dots and dashes only, so they cannot change the sign-in address); a
  next or delta link in Graph's answer is followed only if it starts with this mailbox's own delta address. Tested
  against a pretend Graph only (TC-OPS-11): the first run against the client's tenant is a GL-5 checklist item.

### 18.6 The AI provider (DEC-98)

`models/llm.py` stays the only door. It gains a provider seam with two implementations: Ollama (today's code) and
Anthropic.

- **The approved list.** `PO_DASHBOARD_PROVIDER` names the provider in use and `PO_DASHBOARD_APPROVED_PROVIDERS` lists
  what the client approved in writing, both set in the private deploy repository. The app refuses to start if the
  provider is not on the list; pilot and production have no default. In the `local` profile the app uses Ollama only;
  the bake-off script may call Anthropic, and only with the golden set.
- **One model, no silent fallback.** If the provider is down, or still busy after the retries, documents wait
  (`ModelUnavailable`, as now) and the banner says so. Anthropic can retry a refused request on another Claude model; it
  stays off, because DEC-98 (3) wants no silent change of model. A refusal sends the document to a person. The owner,
  2026-12-02: off for now; it is turned on later only if performance calls for it.
- **The call:** the official `anthropic` Python SDK, pinned, with the model the bake-off picked. The reply is held to
  the existing extraction JSON schema by the API's structured output, so a reply outside the schema becomes rare.
  Current Claude models take no temperature setting and always think a little, so the knob is the effort level,
  measured in the bake-off; the reply limit leaves room for thinking and answer. The fixed instructions and the schema
  come first and are cached, so each document pays mostly for its own text. Document text stays fenced, as now (DEC-09).
- **DEC-54's assumption changes.** "Same text, same reply" held for the 14b at temperature 0, but not for a hosted
  model. A reply that is cut off or outside the schema is still not retried in a loop: the document goes to a person
  with the reason.
- **Retries:** the SDK's own retries are off; the gateway retries 429, 529 (overloaded) and 5xx itself, at most three
  times, honouring `retry-after`, so the count is recorded. Other 4xx errors are not retried.
- **Recorded for each call** (the extraction row and the assistant's log; one migration): provider, model id, prompt
  version, input, output, cache-read and cache-write tokens, retries, seconds, the provider's request id and why the
  reply stopped. Never prompt or reply text.
- **Spending:** a daily token ceiling in settings; past it, documents wait for the next day and the banner says so (a
  guard against a bug that re-reads in a loop). The client also sets a monthly limit in their own Anthropic account.
- **The assistant** (§17) uses the same door and provider. Its questions carry record data, so the client's approval
  covers them too.
- **Built (GL-4, 2026-12-03; TC-OPS-12), with these choices made during the build:**
  - The model is the existing `PO_DASHBOARD_MODEL`, which must be a Claude model id when the provider is Anthropic and
    must not be one for Ollama; `PO_DASHBOARD_EFFORT` and `PO_DASHBOARD_DAILY_TOKEN_LIMIT` have no default. A reading
    queued for one model is never sent to another.
  - The reply limit is 16,000 tokens for documents and questions alike (only what is used is billed).
  - The day's token count is a small file in the data folder, so a restart does not reset it.
  - The SDK is the official `anthropic` package (1.x) with its own retries off, its OpenTelemetry spans off (no
    telemetry), and the address fixed in code so `ANTHROPIC_BASE_URL` cannot redirect it. Anthropic's server-side
    fallback to another model is not sent (DEC-98 (3), the owner 2026-12-02).
  - The document text is still cut to the 14b's window (§6); whether Claude gets more is the bake-off's question (GL-2).
  - The local profile refuses Anthropic, so the bake-off script (GL-2) will need its own way to call the adapter with
    the golden set only.
- **What the client approves (OPEN-47 (a)).** What leaves the PC: each document's text (or the PDF itself, if the
  bake-off picks that) and the assistant's questions with the records they need. Anthropic keeps API data for a limited
  period under its standard terms; zero retention is a separate arrangement, not offered for every model; processing in
  the US only is a request option whose price is to be confirmed. The client reads Anthropic's current terms and data
  pages before signing; the approval does not paraphrase them.
- **The bake-off (GL-2)** compares the text as today against the PDF page itself (Claude reads PDFs and images
  directly, and seeing the table may avoid the demo's column misreads, DEF-039 to DEF-042), and the Haiku, Sonnet and
  Opus tiers at two effort levels. It scores T-1 to T-5, wrong line pairings, invented values, seconds and cost per
  document. The API's own citations cannot be combined with structured output, so DEC-102 (1)'s evidence (page, table,
  row, column) becomes fields in our schema, designed at PD-10.0.

### 18.7 Backups (PD-6.5)

- **What they protect.** Mail can be read again; the work people did on it cannot. The database holds every accept,
  edit and reject, every line closed by hand with its reason, the follow-up history, the people and their sign-ins, the
  audit trail (NFR-03) and, from Phase 10, the learned rules and confirmed vendors and customers. The originals are the
  evidence behind each fact, and the mailbox may not keep them. Without a backup, a dead disk or a bad update means
  reading all the mail again (hours, and the AI provider's cost) and reviewing every document again. Backups do not make
  the app faster; they make it safe to rely on.
- **Size.** In the demo, an email with its attachments and their text took about 250 KB, and the database stays small.
  At 20 to 50 emails a working day that is roughly 1.5 to 3 GB a year. restic stores each file once and only the night's
  changes after that, so 35 nightly copies take little more than the data itself, a small part of a Microsoft 365
  OneDrive.
- **Nightly, inside the app.** At 02:30 client time a loop runs the existing backup (SQLite's online copy, originals
  checked against their hashes, a manifest) into a staging folder on `/data`. Then `restic` copies it to the OneDrive
  folder at `/mnt/backup`, and to an external drive too if the client wants a second copy. restic encrypts, compresses,
  keeps 35 daily copies and checks itself. That OneDrive folder is set to stay on the device, so OneDrive syncs it
  instead of swapping files out.
- **The password** is a secret (§18.4), and a printed copy stays with the client: without it no backup can be read.
- **Visible:** each run is recorded; no successful backup for 36 hours raises a `backup_stale` alert and the banner.
- **Restore:** `po-dashboard restore` from a restic copy into an empty data folder (the existing rule). One restore
  drill on the PC before go-live (the checklist), then monthly (OPERATIONS).
- From Linux only the backup folder is visible, never the rest of OneDrive or C:.
- **Built (GL-4, 2026-12-03; TC-OPS-15):** `ops/offsite.py`, `scheduler/loop.run_backups`, settings
  `PO_DASHBOARD_BACKUP_REPO` and `PO_DASHBOARD_BACKUP_TIME`, restic in the image, the backup folder mounted into the
  app container only. restic 0.20.0 is built from its released source with Go 1.27.5 and fixed parts, without self-update (PT-B.3.1, DEC-111), not Debian 12's (TC-SEC-08). The staging folder is the existing backup (`ops/backup.py`) made inside the data folder and
  removed after each run, so a night needs free disk of about one copy. The password file is `backup-password`; restic
  is given its file name, not its contents, with a cleared environment, and its own output is never kept (it can hold a
  path). The repository must be a folder: network addresses are refused. If the folder's parent is not there (OneDrive
  not mounted) the run fails instead of writing the repository on the container's own disk, which would look like a
  backup and protect nothing. Each run is recorded in `backup-status.json` in the data folder (the data folder's backup
  holds it too, harmlessly). Not yet: the external-drive second copy, and the first restore drill on the client's PC.
  **Fixed 2026-12-22 (DEF-068):** the trim never trimmed. restic groups copies by host and by the folders backed up
  before it applies `--keep-daily`, and each night's staging folder has a new name, so every night was a group of one
  and was kept for ever. The trim now groups by host alone (`--group-by host`), and each copy carries the night's own
  time in UTC (`--time`, with `TZ=UTC` for restic), so a night retried an hour later replaces that day's copy.

### 18.8 Starting after a restart

- Both containers have `restart: unless-stopped`; Docker and Tailscale are systemd services inside WSL.
- WSL starts only when something asks for it, and may stop when nothing keeps it open. A Windows scheduled task, at
  start-up and whether anyone is signed in or not, starts the WSL machine and keeps it running.
- **To check on the client's PC first** (about an hour, before GL-4's build): the WSL version, Tailscale inside WSL,
  and that the scheduled task brings everything up after a restart with nobody signed in, including a Windows Update
  restart. This is the pilot's biggest unknown. If that PC cannot do it, the pilot needs someone to sign in after each
  restart (the client is told), or the cloud server comes sooner.

### 18.9 Release and update

- **CI on Linux:** ruff, mypy and pytest on an Ubuntu runner; the image is built and the reader's hostile-file tests
  run against it. A macOS job keeps the Keychain and `sandbox-exec` tests. Actions are pinned by commit.
  **Built (GL-4, 2026-12-03; TC-OPS-16):** `.github/workflows/ci.yml` has two jobs, `macos` (as before) and `linux`
  (Ubuntu 24.04: lock check, ruff, mypy, the real-documents guard, the test record, `scripts/container_check.sh`, then
  `scripts/linux_tests.sh`). The Dockerfile's `test` stage (CI only, never shipped) is the runtime image plus the dev
  packages, the tests, the evals, the scripts, the docs and git; the whole suite runs in it as the app user with the app
  pointed at the reader container, so every document read, hostile ones included, goes through the container's fence.
  What running it on Linux showed: the tests that replace the macOS reading path skip themselves there and have Linux
  twins; Linux keeps a process's peak memory across `exec`, so the memory test caps address space instead; the golden
  set's pictures differ byte for byte between FreeType builds, so off the Mac only their names are compared; a tmpfs
  `/tmp` is `noexec` unless asked, which the tests need and the app does not. Actions are pinned by commit
  (`actions/checkout` v7.0.1, `astral-sh/setup-uv` v10.4.0); Dependabot proposes the update with the new commit, and a
  change is merged once both jobs are green.
- **Security scans (2026-12-05; TC-SEC-07 to 09):** `.github/workflows/security.yml` runs on every push and every Monday,
  because new vulnerabilities are published against packages that have not changed. **zizmor** (an exact version) audits
  the workflows, including, through GitHub's API, that each pinned commit belongs to its action. **OSV-Scanner** (an
  exact release, checked against a checksum written in `scripts/osv_scan.sh`) fails on any known vulnerability in
  `uv.lock`, and on any issue in the runtime image that has a published fix (the owner, 2026-12-05). The image is built
  so that the second rule holds: every Debian package is upgraded to its latest security update at build, and restic
  comes from its own pinned release instead of Debian 12's (built with Go 1.19). Issues accepted for a reason, each with
  an end date, are in `osv-scanner.toml`. Debian 12 issues with no fix in Debian 12 are listed, not failed. What leaves:
  package names and versions to osv.dev. **Gitleaks** was run once over every
  commit in every ref, local ones included (TC-SEC-09); GitHub's secret scanning and push protection guard new pushes.
  Trivy and Semgrep were considered and not added, on Claude's advice, which the owner took (2026-12-05): OSV-Scanner covers the image, Trivy's own
  Actions were hijacked in March 2026, and ruff's security rules plus the reviews cover the code. The Cloudflare
  security-audit skill is planned for the GL-5 review.
- **The image:** each tagged commit's image goes to GitHub's container registry.
  **Built (GL-4, 2026-12-04; TC-OPS-17):** `.github/workflows/release.yml` runs on a `vN.N.N` tag only. It refuses a commit
  that is not on main or whose four checks (`macos`, `linux`, the OSV-Scanner and zizmor scans; the latest run of each)
  have not all passed (since the 2026-12-11 security review; before, only the two CI jobs), signs in with the job's own token (no
  stored secret) and runs `scripts/release_image.sh`: build, check that nothing that must stay out is in the image, start
  it, push under the version and the commit id, print the digest. The Dockerfile's base images are pinned by digest,
  and Dependabot proposes newer ones weekly. It has run only against a local registry; the first
  tag is its first real run (GL-5). The code is public anyway, and the
  image holds no secret and no data. The private deploy repository pins the image by digest and holds the compose file,
  the WSL settings and the install and backup scripts, with no secrets.
- **Update:** back up, pull the new digest, restart; the app migrates at start after its own safety copy (§11).
  **Roll back:** the previous digest, plus the safety copy if a migration ran.

### 18.10 The closure gap (DEC-99)

The status rule does not change (`status.py`). On the PO page, a closed line whose shipped quantity is below its
invoiced quantity shows "Billed 250, shipments seen 144: billed, not all shipments seen". It never reopens the line
and raises no alert.

### 18.11 Left for production or later

Entra sign-in, Caddy, monitoring and separate-account backups (GL-7; designed in §19); Phase 10's designs
(PD-10.0); the malware scan (still Open, §10); Litestream, only if the client wants a smaller recovery window than a
night.

### 18.12 Watching and supporting the pilot (GL-5; the owner's wish: look after it from home for a few weeks)

Nothing watches the app from outside unless the client says so in writing (no telemetry, DEC-98 (4); accounts and data in
the client's name, DEC-100). Three pieces, none of which gives the owner their documents:

- **The support bundle** (`po-dashboard support-bundle`, `ops/support.py`): one JSON object of counts, times and fixed
  words: mailbox state and minutes since the last good scan, documents and extractions by state, failures in 24 hours,
  alerts by state, the last seven days of model calls (count, seconds, tokens, retries), the banner lines, whether the
  reader's sandbox is there, backup age, disk and database size, and the last 200 log lines. No document text, subject,
  file name, mailbox address, person's name or secret: addresses are masked even in the log lines. The test plants a
  marker in every such field and checks none reaches the bundle (TC-OPS-20). `po-dashboard support-judge` reads a bundle
  and says what needs a look, by plain code, never by a model.
- **A support user with five commands** (`deploy/support.sh`, `install.sh --enable-support-access`): `po-support` has no
  password, no Docker access and no root; `sudo` lets it run `support.sh status|bundle|logs|restart|rollback` and
  nothing else, one exact rule each. `rollback` returns to the image the install kept as `.env.previous`. Off by default;
  three switches turn it off (install flag, Tailscale's SSH door, the tailnet policy).
- **The watch** (`scripts/pilot_watch.sh`, on the owner's Mac): `/health`, `status` and `bundle` over the tailnet, judged
  locally, exit 0, 1 or 2, with an optional macOS notification. The app itself sends nothing (DEC-07).

What this does not give: an alert to the owner's phone from the app (it has no way out but its providers), or any view of
the data. If the owner needs data to find a fault, a person at the client shares the screen.

## 19. Production in the cloud (GL-7; PT-B.0, designed on Opus and approved by the owner 2026-12-15; DEC-107)

*The owner chose on 2026-12-15: Azure, public access with Entra, Contributor for the install only, and backups in a second subscription. For the rehearsal: a free account with $200 of credit, then pay-as-you-go, a $25 budget, and no AI (OPEN-50). The owner approved the design the same day. Still open: OPEN-53, the client's figures for the proposal. Nothing below is built, and no Azure resource
exists. The monthly costs and the one-page comparison with the pilot PC are laptop-only (`real-docs/`), because they
are the client's costs.*

The cloud server is the pilot moved, not a new design. The image, the two containers, the compose file, the reader's
fence, the profiles, the backups, the support bundle and the release rule (§18) stay as they are. What goes is the
Windows layer (WSL, the scheduled task, the C: drive fences). What comes is a Linux server, the platform's secret
store, backup storage in a second account, a front door, and the platform's own alerts.

### 19.1 The shape

```
The client's Azure subscription (US region: East US 2, unless the client's office is nearer another)
└─ Resource group for the app
   ├─ One Linux VM: Ubuntu 24.04 LTS, 2 vCPU, 8 GB (4 GB if the rehearsal shows it is enough); its own managed identity
   │   ├─ OS disk and a separate data disk (/data), both encrypted by Azure, encryption at host on
   │   ├─ Docker Engine: app (127.0.0.1:8000, /data, /run/secrets read-only) + reader (no network), as in §18.1
   │   ├─ Front door on the same machine: Caddy on 443 (variant Q) or Tailscale serve (variant P), §19.3
   │   └─ At boot, before Docker: the Key Vault's secrets copied into /run/secrets, in memory only (§19.4)
   ├─ One public IPv4 address: every outbound call; inbound 443 only (Q) or nothing at all (P); never 22
   ├─ Key Vault: the app's secrets; the VM's identity may read them, nothing else
   └─ Alerts and a budget, to the owner and the client's administrator (§19.8)
A second subscription, for backups only (OPEN-52)
└─ Storage account: one container; versioning and 35 days of soft delete; the VM's identity may write into that container only
Outbound only: graph.microsoft.com, login.microsoftonline.com, api.anthropic.com, the Key Vault, the backup storage,
ghcr.io (image pulls at an update), Ubuntu's mirrors (over HTTPS), Let's Encrypt (Q) or Tailscale (P)
```

- **A VM, not a managed container service.** SQLite needs a local disk with proper locking (§18.1: never a file share),
  the app must be exactly one process, and the reader needs a container with no network, its own users and kernel
  limits. Azure Container Apps and App Service can give none of these cleanly; a VM runs the compose file as the pilot
  does. AKS, a managed database, Front Door, Application Gateway and its WAF are far beyond one server and four people.
- **The server is replaceable; the data is not.** The VM is built from the template (§19.9) and cloud-init. Data lives
  on its own disk, which survives a rebuilt VM, and in the nightly backups. The data disk and the backup storage carry a
  delete lock.
- **Security updates:** Ubuntu's unattended upgrades, with a reboot at 03:30 client time when one is needed (after the
  02:30 backup). Docker comes from Docker's own repository, pinned; the image is pinned by digest as on the PC.
- **Outbound rule:** the network security group allows out only TCP 443, Tailscale's two UDP ports and Azure's own
  host addresses (168.63.129.16 for DNS and the VM agent that Run Command uses, 169.254.169.254 for the metadata service
  where the VM's identity asks for its token). It cannot filter by name (only Azure Firewall can, at many times the server's price), so the allow-list above is
  the design; the rule removes everything else, such as mail sending on port 25.

### 19.2 Why Azure, against a cheaper host

The client is on Microsoft 365. Azure puts the server in the tenant the client already runs:

| | Azure | A cheaper host (DigitalOcean) |
|---|---|---|
| Sign-in for the app (variant Q) | An app registration in the client's own tenant, their own MFA and Conditional Access | The same Entra registration works, but the server sits in another company's account with its own logins |
| Who administers the server | The client's Microsoft admins, with their MFA; every change in the Activity Log | A separate account, a separate password and second factor to keep |
| Secrets | Key Vault, read by the VM's own identity: no secret on the disk, none typed into a script's history | No secret store: read-only files on the disk, as on the PC |
| Backups in a separate account | A second subscription, the same bill; versioning and soft delete out of the server's reach | Object storage in the same account; a separate account means a second company or a second login |
| Admin access with no open port | Run Command through Azure's control plane, logged | The provider's web console |
| Alerts | Platform metrics, Resource Health and Activity Log alerts, free at this size | Free monitoring alerts |
| Against it | More parts (subscriptions, resource groups, roles); no hard spending cap on pay-as-you-go; dearer at list price unless the server is reserved for a year | Fewer parts, a simpler bill |

**Cost, in short** (figures in the laptop-only cost page, read from the providers on 2026-12-15): at list price Azure
costs a little more each month than DigitalOcean for the same memory; with a one-year reservation, which the client can
pay monthly, Azure is the cheaper of the two. **Hetzner was the cheap option on 2026-12-02 and no longer is in the
US:** its US prices rose in 2026 above Azure's, and its object storage is in Europe only. The AI provider's cost is the
same wherever the server runs.

**Chosen: Azure** (the owner, 2026-12-15; OPEN-48). DigitalOcean stays the fallback if the client will not open an Azure subscription.
The design is then the same except that the secrets are files on the disk and the backups go to another company.

### 19.3 Who may reach the app (OPEN-49)

- **Variant Q, public (DEC-97 (3), as decided):** Caddy on 443 with a Let's Encrypt certificate (the TLS-ALPN
  challenge, so port 80 stays shut), HSTS, request size and time limits; the app's sign-in with Microsoft Entra.
  Nobody installs anything; a phone's browser works (OPEN-40 level 1). This is PT-B.2's work.
- **Variant P, private (as in the pilot):** Tailscale on the VM, `tailscale serve` to 127.0.0.1:8000, the client's
  tailnet with their Microsoft sign-in; no inbound port at all. No new code: the users keep the Tailscale app they used
  in the pilot and only the address changes. Each person is a paid Tailscale seat (OPEN-54). DEC-97 (3) would need to
  say that the second factor is at the tailnet, as in the pilot.
- **Chosen: Q for production** (the owner, 2026-12-15; OPEN-49). P is allowed as a first step if the client says yes before PT-B.2 is built,
  because the same image runs behind Tailscale today.
- **Considered and not used:** Cloudflare Access with a tunnel (no open port, free for small teams, but a third company
  would decrypt every page, which the client has not approved); Microsoft Entra application proxy (its connector runs on
  Windows Server); Azure Bastion for admin access (its own monthly price is several times the server's).

**Variant Q's sign-in (PT-B.2; corrected 2026-12-18, DEC-109).** Everything here applies in the `production` profile only.
`local` and `pilot` keep today's sign-in, and a test holds that. Variant P runs with the `pilot` profile.

*The registration.* Separate from the Graph one: one tenant, one return address, delegated `openid profile email` only, and
a certificate from the Key Vault, never a client secret. "Assignment required" is on, so only people the client's
administrator assigned get a token (Microsoft exempts Global Administrators; People stops them). It asks for two optional
claims in the ID token: `amr` (how the person signed in) and `acct` (member or guest). The file is `deploy/azure/entra-app.json` and
the administrator's steps `deploy/azure/SIGN_IN.md` (PT-B.2.5).

*The flow.*
1. `/sign-in` shows one link, "Sign in with Microsoft", to `/sign-in/microsoft`. That makes the `state`, the nonce and the PKCE
   verifier through MSAL and puts them in a cookie: encrypted with a key made when the app starts, 10 minutes, `HttpOnly`,
   `Secure`, `SameSite=Lax` (it must come back from Microsoft). Nothing is kept on the server, so strangers cannot fill its
   memory. A restart only means starting again.
2. Microsoft returns to `/sign-in/microsoft/callback` with a code. The app compares `state` with the cookie, deletes the cookie,
   and exchanges the code through MSAL: at most eight at once and two from one address, 10 seconds a call. The return
   address is built from the configured public name, never from the request's `Host`.
3. The token is checked (below) and the person found. The answer is a small page that moves on to `/` by itself, not a redirect:
   the session cookie is `SameSite=Strict`, and a browser does not send it on a redirect that began at Microsoft.

*The token check is the app's own.* MSAL does not validate ID tokens (since 1.38), so `auth/entra.py` does, with PyJWT:
- signed with RS256 by a key from `login.microsoftonline.com/<tenant id>/discovery/v2.0/keys`; no other algorithm, host or key;
- `iss` is that tenant's v2.0 issuer, `tid` the tenant, `aud` the registration; `exp` and `nbf` hold within two minutes; the nonce matches (MSAL sends Microsoft its SHA-256);
- **`amr` contains `mfa`,** `acct` is 0 (not a guest) and `oid` is there. A missing claim is a refusal, never a pass.

*Who gets in.* A valid Microsoft account is not enough: the person must be in People and not disabled.
- An admin adds an email and a role, with no password. At the first sign-in the Microsoft user name is compared with that email once, and the
  `oid` is stored. From then on only `oid` counts: Microsoft says not to authorise by a name or an email, because both can change hands.
- The server's `user create-admin <email>` makes the first admin, with no password. People brought from the pilot are linked the same way, and
  their old passwords are never accepted.
- A Microsoft account that was deleted and made again has a new id and is refused. An admin presses "Unlink Microsoft account" in People
  (on the server: `po-dashboard user unlink <email>`, for when it is the only admin's); the next sign-in links by user name again. It ends the person's
  sessions and is audited.
- Password sign-in, changing a password, resets and temporary passwords are off. A refusal says what to do in plain words. It is
  audited only when the token itself was genuine, so a stranger cannot fill the audit trail with made-up callbacks.

*The client's MFA policy (OPEN-57).* The app refuses a sign-in without `mfa`. Security Defaults do not ask every time, so the client
needs Conditional Access for this app (Entra ID P1, part of Microsoft 365 Business Premium), or per-user MFA. This is settled before go-live (OPEN-53 (e)).

*The break-glass admin (OPEN-56),* for the day Microsoft sign-in fails:
- **Closed by default.** `/sign-in/emergency` answers 404 until `po-dashboard break-glass open` is run on the server; it closes by itself after an hour,
  or with `break-glass close`, which also ends any break-glass session. The owner's support user gets that command (§18.12), because the Azure portal needs the same Microsoft sign-in that is down.
- **One account,** with no email to guess: the page asks for a password (argon2id) and a 6-digit code (RFC 6238, one step of drift, each code once).
  An admin signed in through Entra sets the password in People. The code's secret is in the Key Vault (`break-glass-code-secret`) and the password's
  hash in the database, so neither place holds both. The client holds the password and the phone; the owner can open the page but not sign in.
- **No recovery codes:** a lost phone means a new secret in the vault and a restart. It does not count as the "other admin" in the last-admin rule.
- The lockout works as for any password; opening the page again clears it. Opening it, each try and each sign-in are audited, and every admin sees a
  banner while the page is open and for 7 days after a break-glass sign-in.

*Limits.* Standard Caddy has no rate limiter and a plugin means a custom build, so there is none. What a stranger can reach is the sign-in page, the
two Microsoft routes and `/health`: while the break-glass page is closed, no password is checked and nothing is stored. Caddy caps size and time, and the app caps token exchanges.
- **Microsoft not answering (DEF-063).** The first sign-in after a start reads Microsoft's addresses. One visitor waits for that and the others are
  told at once to try again; after a failure everyone is told so at once for 15 seconds. So the rest of the app, above all the emergency page, keeps answering.
- **What is left (DEF-066).** A stranger who sends made-up codes without stopping can block only people who share their internet address. One with
  four addresses or more can still take all eight places. People already signed in, and the emergency page, are not affected.

*Sessions* keep their rules (30 minutes idle, 12 hours at most). Someone removed in Entra can therefore keep an open session that long, unless an admin
disables them in People, which ends it at once. Sign-out ends the app's session, not Microsoft's, and the next sign-in asks which account to use.
In production the session cookie is named `__Host-po_session`, which a browser accepts only over HTTPS and only from this exact host.

*Stored (migration 0016, columns added only):* on a person, the Microsoft object id (unique) and whether it is the break-glass account; on a session, how it
began. The password column cannot be empty, so people without one hold a marker that no password matches.

**Caddy (PT-B.2; built in PT-B.2.4, `deploy/caddy/`).** A third container, only in `deploy/compose.production.yaml`, on the host's network, with a read-only
root and no shell. It runs as an ordinary user (10002) with no capability; `cloud-init.yaml` opens ports from 443 up to ordinary users, which is what lets it.
- Port 443 over TCP only, so HTTP/1.1 and HTTP/2; the certificate by the TLS-ALPN challenge from Let's Encrypt and no other authority. Its admin interface is off.
- It passes on only the configured name, replaces any `X-Forwarded-For` a visitor sends (so the audit trail shows the real address), caps a request at 3 MB
  (uploads are 2 MB) and limits headers and slow requests. It serves no file. There is no access log, and an error is logged without the request's address or
  headers, because a callback's address holds a code.
- **Built from source (DEC-109 (6), DEC-110):** Caddy 2.11.9 is older than Go's fixes of 2026-12-08, and here that code does face the internet. It is built with
  Go 1.27.5, with only the modules the settings file uses, from a pinned Go image and `go.sum`. The result goes into an empty image. It joins the weekly scan
  and Dependabot. The certificate libraries inside it are newer than the ones Caddy 2.11.9 asks for, which keeps out `go-jose` v3 and its four advisories with no fix (DEC-110).
- `scripts/caddy_check.sh` builds it and attacks it with the limits of the compose file, beside a stand-in for the app (CI's Linux job). Only the certificate
  differs there.
- **The web name:** one under the client's own domain is recommended. Azure's free name is not on the Public Suffix List, so Let's Encrypt may count it in one
  weekly limit with every other `azure.com` name (OPEN-53 (g)).

**Settings (production):** `PO_DASHBOARD_ENTRA_TENANT_ID` and `PO_DASHBOARD_ENTRA_CLIENT_ID`, both real ids (`common` and `organizations` are refused), and exactly one
public name. Without them, the two certificate secrets or the code secret, the app does not start.

**Test cases for PT-B.2.** Each enters `test-evidence/test_record.toml` with its tests as its step is built, because the record refuses a case whose tests do not exist.

| Case | What it proves | Step |
|---|---|---|
| TC-SEC-10 | A Microsoft token is refused for each thing wrong with it: signature, algorithm, key, issuer, tenant, audience, nonce, time, no `mfa`, a guest, a missing claim | PT-B.2.1 |
| TC-SEC-11 | Only a person in People gets in. The first sign-in links them once; after that a changed or reused email gives nobody access | PT-B.2.2 |
| TC-SEC-12 | A callback with no cookie, an old one, another browser's or a wrong `state` is refused; no code, token or state is in a log, the database or a page | PT-B.2.2 |
| TC-SEC-13 | In production no password route works except break-glass; `local` and `pilot` sign in as before | PT-B.2.2 |
| TC-SEC-14 | Break-glass is closed by default, opens for one hour, needs both factors, takes a code once, locks, is audited and shows a banner | PT-B.2.3 |
| TC-OPS-24 | Caddy answers on 443 only, with no admin interface; a forged address header, an oversized request and a wrong host name get nowhere | PT-B.2.4 |
| TC-OPS-25 | The registration file asks for one tenant, one return address, three scopes and the two claims, and nothing else | PT-B.2.5 |
| TC-OPS-26 | On the cloud server only root can reach Azure's metadata service and agent; Caddy's and the app's users are refused, and Docker waits for the rules | DEF-064 |
| TC-SIGN-12 to 15 | In Chrome, through the real Caddy with a pretend Microsoft: sign-in, each refusal in plain words, break-glass, sign-out | PT-B.2.6 |

**Only the rehearsal can prove (PT-B.4), and checks first:** that real Entra ID tokens carry `amr` and `acct` as Microsoft documents, and that a real certificate is issued.

### 19.4 Secrets on Azure

- **Key Vault** in RBAC mode, with soft delete and purge protection. Its network rule lets in only the VM's subnet; an
  administrator adds their own address for the minutes they set a secret, and the runbook says so.
- **The VM's managed identity** has the Key Vault Secrets User role on this one vault. At boot, a small systemd service
  (in the private deploy repository) asks the Azure metadata service for a token, reads each secret, and writes it into
  `/run/secrets` (memory only, mode 0400, the app's user) before Docker starts. `FileSecrets` (§18.4) does not change.
  Nothing secret is on the disk, so a copied disk holds none. **One exception (PT-B.2):** Caddy keeps its certificate's private
  key on the data disk, in a folder the app cannot read, so that a restart does not ask for a new certificate each time.
  It opens no data, is not in the backups, and can be revoked and replaced in minutes.
- **Who sets them:** the client's administrator (Key Vault Secrets Officer), or the owner while installing if given the
  role (OPEN-51), typing each value at a hidden prompt. To rotate a secret: a new version in the vault, then a restart.
- **The secrets:** as in the pilot (`anthropic-api-key`, `graph-certificate-pem`, `graph-certificate-thumbprint`,
  `backup-password`), plus in variant Q `entra-certificate-pem`, `entra-certificate-thumbprint` and `break-glass-code-secret`. The backup storage needs no secret: the
  VM's identity writes to it (§19.5).
- **The metadata service answers root and the app's user only (DEF-064, DEC-111).** It would otherwise answer any process on the VM, and its answer opens the
  whole vault. Caddy faces the internet, is on the host's network and holds none of the app's secrets, so it must not be able to ask. The server's
  own firewall rules (`/etc/po-fence.nft`, from `cloud-init.yaml`) refuse everyone but root and the app's user (10001) at 169.254.169.254, and
  everyone but root at the VM agent's address 168.63.129.16 (ports 80 and 32526; its name service stays open). `po-fetch-secrets` and Azure's agent are root. Docker does not start without the
  rules. `scripts/fence_check.sh` tests them on the server's Ubuntu (TC-OPS-26, CI's Linux job). The app's user is let through for
  restic's sign-in to the backups (PT-B.3.1, OPEN-58, §19.5): it already holds every secret the answer opens. The reader has no network. The service also refuses
  a request without its `Metadata: true` header, which a forged request from a document cannot add (SSRF, §10).
- **Later, not now:** on Azure, the VM's identity can stand in for the certificates of both app registrations (a
  managed identity as a federated credential), leaving no secret to rotate. It needs a change in `graph_auth.py`;
  considered after go-live.

### 19.5 Backups to a separate account (PT-B.3; OPEN-52, chosen by the owner 2026-12-15; planned and approved 2026-12-21, DEC-111)

- **Where:** a storage account in a second subscription of the client's tenant, used for nothing else, in the same
  region as the server (OPEN-59, the owner, 2026-12-21). Blob versioning, 35 days of blob and container soft delete,
  change feed with point-in-time restore for 34 days, no public access, TLS 1.2 or later, no shared key, and a delete
  lock on the account. No rule removes old versions (DEC-117: such a rule undid the 35 days). A disaster
  that destroyed the region's storage would reach the server and the copies alike; the owner accepted that rather than
  a second region.
- **The firewall (found while planning PT-B.3).** Azure ignores address rules for requests from the same region: "IP
  network rules have no effect on requests that originate from the same Azure region as the storage account"
  (Microsoft's network-security limitations page, read 2026-12-21). PT-B.1's template lets in only the server's
  address, so the server would have been refused. The rule becomes the server's subnet: `main.bicep` adds a
  `Microsoft.Storage` service endpoint to the subnet beside the Key Vault's and gives its id as an output, and
  `backup.bicep` lets in that subnet (a virtual network rule, which Microsoft allows across subscriptions). The
  address list stays, empty by default, for an administrator who restores from their own computer. A rebuilt server in
  the same subnet needs no change; one in a new network needs the rule changed. The rehearsal checks that the network
  rule's HTTPS allowance carries the traffic.
- **Who can write:** the VM's identity has Storage Blob Data Contributor on the one container only. Microsoft's role
  definition (read 2026-12-21) lets it read, write and delete current blobs (restic's pruning needs that) and delete
  the container itself. It has no `deleteBlobVersion` and no `permanentDelete`: only Storage Blob Data Owner has
  those. So a stolen server can spoil the current copies, or delete the container, but each overwritten or deleted
  blob stays as a version for 35 days and a deleted container stays in soft delete for 35 days. Turning any of that
  off needs rights on the backup subscription, which the server does not have.
- **Bringing the copies back after damage:** the client's administrator (Owner of the backup subscription) restores a
  deleted container, then runs point-in-time restore to the last good night: one operation for the whole container,
  where undeleting restic's files one by one would mean thousands. Point-in-time restore needs versioning, change feed
  and soft delete, and its window must be at least a day shorter than soft delete: 34 days. The steps go in
  OPERATIONS, and the rehearsal does it once (§19.11).
- **How restic signs in (OPEN-58, the owner, 2026-12-21: (a)):** restic 0.20 uses Microsoft's own library. Given no
  key and no SAS, it asks the metadata service for the VM's identity, renews the token itself during a long first
  upload, and needs no secret. Since DEF-064 only root may ask, so the fence now also lets the app's user (10001)
  reach 169.254.169.254, and nothing else changes: Caddy and every other user stay refused, and Azure's agent address
  stays root only. What the app's user gains is a token for the Key Vault, whose every secret it already holds in
  `/run/secrets`, and one for the backup container, which it writes each night anyway. Not chosen: a root service that
  hands the app a storage-only pass (a user-delegation SAS, which needs Storage Blob Delegator on the whole account, a
  timer and a file, and lapses during a long first upload), and backups run by root outside the app (more parts, and
  the banner needs the result back).
- **How the app uses it:** `PO_DASHBOARD_BACKUP_REPO=azure:restic:/` and `PO_DASHBOARD_BACKUP_ACCOUNT=<the storage
  account's name>`. A network address is still refused, except `azure:` in the production profile. restic gets the
  cleared environment plus `AZURE_ACCOUNT_NAME` and `AZURE_TOKEN_CREDENTIALS=ManagedIdentityCredential`, so only the
  VM's identity is tried, never a CLI or environment credential. Whether the repository exists is asked of restic
  (`cat config`; exit code 10 means there is none), not of a folder. restic's cache sits on the data disk, outside
  what is backed up. Each night also reads back a thirtieth of the stored data (`check --read-data-subset`), so every
  part is read once a month: a remote store has to show it can give the data back. Otherwise the nights are as in
  §18.7: the staging copy, 35 daily copies, the `backup_stale` banner.
- **The restic build (OPEN-60, the owner, 2026-12-21: (a)):** restic now talks to Azure over the internet, so three of
  the seven accepted Go advisories (DEC-108) are in code it uses as a client: JSON decoding (GO-2026-7038), a proxy
  flaw (7049; no proxy is set) and IDNA host names (7051). Everything that reaches that code comes from Azure over TLS
  or from the metadata service, so the worst case is a failed night. As for Caddy (DEC-110), restic 0.20.0 is built
  from its source with Go 1.27.5, `golang.org/x/net` 0.64.0 and `github.com/pkg/sftp` 1.13.13, which removes the
  seven, and without the `selfupdate` build tag, which leaves self-update and its OpenPGP code out. The build shows
  whether GO-2026-5932, matched to the `x/crypto` module, goes too. The pilot gets the same binary: there is one
  image. **Built 2026-12-21 (PT-B.3.1):** `deploy/restic/go.mod` is restic's own with those parts raised; Go's
  vulnerability checker and OSV-Scanner find nothing, GO-2026-5932 included, so `osv-scanner.toml` accepted nothing then (Pillow GHSA-rr9w-vmjp-9cg9 has been accepted since 2026-12-22, DEC-112).
  restic's own tests pass with the raised parts, but four that need FUSE, Python or an ordinary user, which fail the
  same way with restic's own parts in that container.
- **Restoring:** onto a rebuilt or fresh server, which has a new identity: the administrator deploys `backup.bicep`
  again with the new `vmPrincipalId` and subnet, then `po-dashboard restore --from-restic azure:restic:/`. From the
  administrator's own computer: restic with the Azure CLI credential, with their address added to the firewall for the
  minutes it takes, as for the Key Vault.
- **Not used:** OneDrive from a server, which needs a person's token that lapses; Azure Backup for the whole VM,
  because the server is rebuilt from the template and restic holds the data; immutable (WORM) storage, because restic
  must delete what it prunes, and versions with soft delete give the same 35 days.
- **Built 2026-12-23 (PT-B.3.3, TC-OPS-28):** `main.bicep` adds a `Microsoft.Storage` service endpoint beside the Key
  Vault's and gives the subnet's id as the output `subnetId`. `backup.bicep` takes it as `serverSubnetId` (required) and
  lets in that subnet by a virtual network rule; `allowedIps` is empty by default. The shared-key parameter is gone: the
  account is written with it off, so no parameter can turn it on. The blob service has change feed (kept
  `recoveryDays`) and point-in-time restore for `recoveryDays` minus one (34) days, beside versioning and soft delete.
  The account sends its write log (`StorageWrite` only) to a Log Analytics workspace in the same group (30 days, capped
  at 1 GB a day). A log search alert (`<prefix>-backup-missed`, every 15 minutes) counts successful `PutBlob`,
  `PutBlock` and `PutBlockList` over the last 36 hours and fires on none; a log that does not exist yet counts as none.
  An activity log alert reports a change to the account, its blob service, lifecycle rule, lock, roles, log setting,
  alert or workspace, and a restore, to its own action group. Five new tests read the compiled templates (and the old ones were updated), and seven
  deliberate breaks fail them. **Proved only at the rehearsal:** that Azure accepts the cross-subscription subnet rule,
  that versioning, change feed and point-in-time restore work together, that the log reaches the workspace, and that
  the missed-backup alert fires (and not before the first night's backup).
- **Runbook (PT-B.3.4, OPERATIONS §20):** each alert and what to do; a missed backup; a rebuilt server (its new identity needs the
  role, so `backup.bicep` is deployed again); a deleted container (undelete first: Microsoft says point-in-time restore cannot bring
  back a container removed with Delete Container) and spoiled copies (point-in-time restore, no range needed, the account holds only
  the `restic` container); the monthly drill and a quarterly check. The container-undelete CLI's output field is confirmed at the rehearsal.
- **Reviewed on Opus 2026-12-31 (PT-B.3.5; DEC-117).** The server's rights are as designed: one role on one container, no key, no way to
  remove a version or turn the protection off, and Caddy still cannot ask for the identity. Five findings, all fixed:
  (1) DEF-077: Azure counts a version's age from its first write, "not when the version became a previous version" (Microsoft's lifecycle page, read
  that day), so the rule for versions older than 35 days would have removed the old files a stolen server had just deleted. The rule is
  gone; pruned files stay as versions, a little each night. (2) DEF-078: 36 hours is not an alert window Azure lists, so the window is 48 hours and the query looks back 36; one email
  a day, not one every 15 minutes. (3) DEF-079: a server that deleted the copies and kept writing raised nothing. Deletes are now logged and have an alert
  (`<prefix>-backup-deleted`), and both change alerts also watch the alerts themselves, new roles, Run Command and disk copies.
  (4) DEF-080: a restore unpacked into memory (`/tmp` in the container); it now unpacks on the data disk. (5) DEF-081: the runbook said to
  change every secret after a break-in, which would have locked the app out of its own backups, and did not take away the server's sign-in.
  **What remains:** a stolen server can read all the copies (it holds the same data and the password), and can spoil them by overwriting, which raises no alert.
  They come back by point-in-time restore for 34 days, which is why the monthly drill may not be skipped. Its sign-in also works against Azure's own address
  from anywhere, where it can delete the container; that is in the Activity Log and is reported.
- **Restore drill:** at the rehearsal, onto a fresh VM (which also proves the move from the PC, §19.10), and a wiped
  container brought back by point-in-time restore; then monthly, as in OPERATIONS.
- **Proved before the rehearsal (PT-B.3.2):** in a container on the Mac and in CI, restic signs in through a stand-in
  metadata service, past the fence, and writes to Microsoft's storage emulator, Azurite (or a stand-in, if Azurite
  will not take the token). Azurite has no versioning, soft delete or point-in-time restore: those are the
  rehearsal's.
- **Built 2026-12-22 (PT-B.3.2, TC-OPS-27):** `ops/offsite.py` takes a `Repository` (a folder, or `azure:` with the
  account and a cache) from `repository()`, which refuses `azure:` outside production and any other network address;
  the settings refuse the same at start, with Azure's own name rules for the container and the account.
  `compose.production.yaml` sets `azure:restic:/` and lays an empty, read-only folder over the pilot's backup mount;
  the account's name goes in the env file. Three things found while proving it: restic sends an empty access tier
  unless told one, which Azurite refuses (Azure ignores it), so the app names `Hot`, the tier priced in §19.9; restic
  exits 10 only when the container exists and the config does not, and keeps retrying for about 15 minutes when the
  container itself is missing, which the template prevents by making the container; and when the config is gone but
  the keys are there, restic's `init` refuses, so a damaged repository is a failed night, never a second repository.
  `scripts/azure_backup_check.sh` runs the real image on a Docker network with no way out, in Azure's link-local range:
  a stand-in metadata service at 169.254.169.254, Azurite 3.38.0 answering HTTPS as `<account>.blob.core.windows.net`
  with a throwaway certificate authority and taking tokens only, and the fence from `cloud-init.yaml` loaded into the
  app container's network. Two nights, a third from `po-dashboard backup-now`, a restore from the command line and from
  code, a wrong password, nothing readable in the store, and the damaged repository all behave as written.

**Test cases for PT-B.3.** Each enters `test-evidence/test_record.toml` as its step is built.

| Case | What it proves | Step |
|---|---|---|
| TC-SEC-08 (changed) | restic in the image is built from source with the fixed Go parts and without self-update | PT-B.3.1 |
| TC-OPS-26 (changed) | The fence lets the app's user reach the metadata service, and still refuses Caddy, everyone else and the agent address | PT-B.3.1 |
| TC-OPS-27 | A night's backup to `azure:` as the server's identity, past the fence, and a restore from it; `azure:` refused outside production | PT-B.3.2 (built 2026-12-22) |
| TC-OPS-28 | The backup template: only the server's subnet let in, change feed, point-in-time restore, the alerts, and no shared key | PT-B.3.3 (built 2026-12-23) |
| TC-OPS-29 | The runbook (OPERATIONS §20) explains every alert the templates make, gives the restore commands the app really has, and puts undelete before point-in-time restore | PT-B.3.4 (built 2026-12-26) |

### 19.6 Size

- 2 vCPU, 8 GB: the app, the reader's 2 GB fence and the OS, with room to spare. B-series VMs are burstable: they bank
  CPU credits while idle and spend them while a scan's OCR runs. That suits a 5-minute poll and one document at a
  time.
- **Measured at the rehearsal:** peak memory during the hostile-file tests and a 50-document run, and whether the CPU
  credits ever run out. If the peak plus 1 GB of headroom fits in 4 GB, the client can take the 4 GB size (half the
  price). A resize is one restart.
- **A one-year reservation** (paid monthly) brings the price down by about two fifths, but only after one or two
  months of real running confirm the size. It is the client's choice.

### 19.7 Admin and support access

- **No SSH or admin port is open, ever,** in either variant.
- **The owner's support** stays as in the pilot (§18.12): the `po-support` user with five commands, reached over the
  client's tailnet. In variant Q that tailnet holds only the people who support the app, not the users. The owner's
  `pilot_watch.sh` works unchanged.
- **The client administrator's way in:** Azure's Run Command (root on the VM, through the control plane, logged in the
  Activity Log), for the day Tailscale or the app will not start. No local password account is made, so the serial
  console stays unused.
- **The owner's rights in Azure** (OPEN-51, chosen by the owner 2026-12-15): a Contributor role on the app's resource
  group for the install, removed afterwards, and no rights on the backup subscription at any time. **Found while
  building PT-B.1:** the template makes role assignments and locks, which Contributor may not do, so someone who is Owner
  of the resource group runs the two deployments: the client's administrator (the owner, 2026-12-18; OPEN-55).

### 19.8 Monitoring that reaches the owner (the app still sends nothing; PT-B.3, OPEN-61)

- **Built in PT-B.1:** CPU above 90 % for 30 minutes; Resource Health (unavailable or degraded); the Activity Log for
  changes to the network rule, the VM, the Key Vault and the locks; a budget on each resource group. Each emails an
  action group holding the owner and the client's administrator. Emails cost nothing.
- **Added in PT-B.3, free:** the same kind of change alert in the backup subscription, for the storage account's
  settings (versioning, soft delete, point-in-time restore, the firewall), its lock and its role assignments, with its
  own action group. Anyone turning the protection off is reported to both people at once.
- **A missed backup, with nobody looking (OPEN-61 (a), chosen by the owner 2026-12-21):** the storage account sends its own access log
  (the operation, the time, the caller's address and the blob's name, which restic makes random: no data, nothing from
  the server) to a Log Analytics workspace in the backup subscription. A log search alert fires when no blob was
  written for a day and a half. A metric alert cannot do this: Azure sends no metric when nothing happens, and
  Microsoft's troubleshooting page warns that such sparse metrics do not fire rules as expected. The rule costs $0.50
  a month at Azure's lowest listed frequency (15 minutes; Azure's price list, 2026-12-21), and the log is a few
  megabytes a month. It sits in the backup subscription, so a stolen server cannot silence it. **A second rule (DEC-117), another $0.50 a month,** reports the container
  or 50 or more backup files deleted within a day. The server's own logs
  still stay on the server.
- **Not chosen (OPEN-61 (b), the owner, 2026-12-21): an outside check of the app.** An Application Insights standard test opening
  `/health` every 15 minutes from three places would cost about $4.30 a month ($0.0005 a run, price list, 2026-12-21).
  The VM's own health alert covers a server that is down; an app that is down while the server is up shows on the
  banner and in `pilot_watch.sh`.
- **The app's own health** (scan age, backup age, reader, disk) still comes from `pilot_watch.sh` over the tailnet and
  from the in-app banner, as in the pilot. No agent on the server.
- **To read again before the rehearsal:** the price of change feed and of log ingestion. At this size each is cents a
  month.

### 19.9 The template: Bicep

- **Bicep, not Terraform** (PT-B.1). It is Azure's own: no state file to store, lock and protect (Azure holds the
  state), `what-if` shows each change before it is made, and nothing is needed beyond the Azure CLI. Terraform's gain
  is one tool for many clouds, which matters only if DigitalOcean is chosen. In that case: no template tool, just
  cloud-init and the install script for one droplet.
- **Two files:** `deploy/azure/main.bicep` (the app's resource group: network, rule, IP, VM, disks, Key Vault, roles,
  alerts) and `deploy/azure/backup.bicep` (the backup subscription). They hold no client name and no secret, so they
  can live in this public repository. The parameter files (region, size, names, the admin group's id, the alert emails,
  the tenant id) live in the private deploy repository (DEC-97 (4)).
- **Incremental mode only,** so a run never deletes something missing from the template. The data disk and the
  storage account carry delete locks.
- **Built (PT-B.1, 2026-12-18; TC-OPS-23).** `main.bicep`, `backup.bicep`, `cloud-init.yaml` (the VM's first start:
  updates, Docker from its own repository with its key checked, the data disk mounted and never formatted over, the
  secrets copied from the vault into memory before Docker starts, SSH off), two example parameter files with
  placeholders only, and a README with the order of deployment. Security-critical settings are written as plain values,
  and 13 tests compile the templates with Bicep 0.49.2 and read the result: only 443 in and no administration port; a
  fixed short list out; no password; the VM's identity may read the one vault and write one container, and nothing
  else; purge protection, soft delete and locks; Docker's key matches its published fingerprint. CI installs Bicep with
  its checksum checked and requires the tests there. Nothing has been deployed: Azure accepting the templates and the
  VM's first start are PT-B.4's proof. Choices made while building, all inside the design: the subnet has no implicit
  outbound access (the public address is the one way out); the backup storage allows only the server's address through
  its firewall (PT-B.3 found that Azure ignores this within one region, so the server's subnet is let in instead: §19.5), and no shared key (restic can sign in as
  the server's identity, PT-B.3 found); disk encryption at
  host needs a feature registered once per subscription (README); the vault is reached only from the server's subnet,
  plus addresses listed for the minutes a secret is set.

### 19.10 Moving from the PC to the cloud, and back (the rollback for PT-B.5)

1. **One mailbox reader at a time.** Two installations reading the same mailbox would each fill their own database. So
   the PC's app stops first.
2. Take a last backup on the PC. Restore it into the VM's empty data folder (`po-dashboard restore`, §18.7). Start the
   app and check that the scan continues from its saved place and the counts match.
3. People switch to the new address. The PC stays stopped but intact for 30 days.
4. **The rollback:** stop the cloud app, restore its latest backup onto the PC, start the PC. After 30 days the client
   wipes the PC's copy (its disk is encrypted, C1).

### 19.11 The rehearsal in the owner's own Azure account (PT-B.4; DEC-106 (3))

- **The account (OPEN-50, the owner, 2026-12-15):** a free Azure account with $200 of credit, whose spending limit is
  on, then pay-as-you-go. A spending limit exists only on credit subscriptions; pay-as-you-go has none, only budgets,
  which warn but stop nothing. The credit lasts 30 days from sign-up, so the account is opened only when PT-B.1 to
  PT-B.3 are ready, and the rehearsal runs inside those 30 days where it can. After the move to pay-as-you-go the
  teardown date is the only real cap. Set before anything is created: a $25 budget with alerts at 50, 80 and 100 %;
  two named resource groups (the app, and one standing in for the backup subscription), tagged with a delete-by date;
  and the teardown written.
- **Made-up data only:** mail from the folder source with made-up `.eml` files. Not Gmail, whose test inbox holds real
  mail (DEC-78), and not Microsoft 365, which the owner's account does not have. Graph is proved only at the pilot. No AI
  (OPEN-50): documents wait and the banner says so, which also proves the fail-closed path.
- **The image:** `v0.1.0` by digest if it is tagged by then; otherwise a named commit of `main`, built on the VM.
- **What it proves:** the template, twice from empty. The secrets reach `/run/secrets` and are on no disk. The reader's
  self-check and `container_check.sh` pass. From outside, a port scan finds only 443 (Q) or nothing (P). Variant Q: a
  test user with MFA gets in; one without MFA, a user missing from People, and a user from another tenant are refused.
  A night's backup. A restore onto a fresh VM. The server's identity can write a backup but cannot delete an older
  version or a soft-deleted copy, nor turn versioning off. A wiped container comes back by point-in-time restore. A
  skipped night raises the missed-backup alert, and turning versioning off raises the change alert (§19.8). The
  server reaches the backups through its subnet's rule, and a request from any other address is refused. A restart and an unattended-upgrade reboot. A budget alert
  and a VM-down alert reach the owner. Azure accepts the templates (`what-if`, then the deployment), and the first start
  works: the data disk is mounted, Docker runs, the secrets are in memory, SSH is off. Peak memory and CPU credits are
  measured (§19.6).
- **Kept cheap:** the VM is stopped (deallocated) whenever it is not being used; then only the disks and the address
  cost anything.
- **Teardown:** both resource groups deleted, the Key Vault purged once its short retention ends (the rehearsal sets
  7 days), the Entra test registrations and the test user removed, and the subscription's resource list checked
  empty. What it cost is written in PLAN.

### 19.12 What the client does, if they say yes (for PT-B.5)

Open an Azure subscription in their tenant, and a second one for backups. Their administrator runs the two
deployments, because they make role assignments and locks (OPEN-55). Give the owner the install role for the
install (OPEN-51). In variant Q: consent to the sign-in registration, add the DNS name (a name under their own domain,
or Azure's free name), and turn on a policy that asks for MFA at every sign-in to this app: Conditional Access, or per-user
MFA without it (OPEN-57). Keep the break-glass password and phone somewhere safe. Sign the client agreement
(GL-7), which this design does not cover.
