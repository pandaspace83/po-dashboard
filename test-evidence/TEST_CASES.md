# Test cases

*Built from [test_record.toml](test_record.toml) by `scripts/test_record.py`. Do not edit by hand.*

PO Dashboard (RaceSpec Internal Dashboard). Scope: Phase 0 and Phase 1: sign-in, people, vendors, purchase orders, imports, the QuickBooks starting load, entries by hand, Home, Open items, Audit, page behaviour, security and speed.

**302 cases:** 90 Critical, 183 High, 29 Medium; 14 terminal, 197 automated, 86 browser, 5 owner only.

Latest Chrome run: 12/31/2026, Google Chrome 159.0.8154.113, by Claude, scripts/browser_evidence.py, on commit 407f7ff with uncommitted changes: **86 of 86** browser cases pass. Automated tests: `uv run pytest`. Defects: [DEFECTS.md](DEFECTS.md). Sign-off: [SIGN_OFF.md](SIGN_OFF.md).

**To run them by hand:**

- cd ~/Projects/po-dashboard
- export PO_DASHBOARD_DATA="$HOME/Projects/po-dashboard-check-data"   (a throwaway folder; never the real one)
- uv run po-dashboard user create-admin boss@example.com   (choose a password, twice; nothing shows as you type)
- uv run po-dashboard serve   (leave this window open), then open http://127.0.0.1:8000 and sign in
- Made-up files to use, all in tests/data: vendors_sample.xlsx, vendors_problems.csv, purchase_orders_sample.csv, purchase_orders_bad_row.csv, quickbooks_open_pos_110526.csv
- Run the cases in the order listed: later cases use what earlier ones created.
- Clean up afterwards: Ctrl-C in the server window, then rm -r "$HOME/Projects/po-dashboard-check-data" and unset PO_DASHBOARD_DATA

## Summary

| ID | Title | Priority | How | Claude, Chrome | Owner, last result |
|---|---|---|---|---|---|
| [TC-SET-01](#tc-set-01) | Set-up states the 9 GB model download and never starts it without a yes | High | Terminal | — | — |
| [TC-SET-02](#tc-set-02) | The first admin is made in Terminal with a hidden password prompt | High | Terminal | — | Pass 11/04/2026 |
| [TC-SET-03](#tc-set-03) | The app stays local: it refuses other host names and a model server off this Mac | Critical | Automated | Automated tests | — |
| [TC-SET-04](#tc-set-04) | The commit guard refuses real documents and secrets outside tests/data | Critical | Automated | Automated tests | — |
| [TC-SET-05](#tc-set-05) | The data folder and database are private to the Mac's user, and upgrades are safe to repeat | High | Automated | Automated tests | — |
| [TC-SIGN-01](#tc-sign-01) | A signed-out visitor sees only the sign-in page | Critical | Browser | Pass 12/31/2026 | Pass 11/04/2026 (Safari, Chrome) |
| [TC-SIGN-02](#tc-sign-02) | A wrong password and an unknown email get the same message | Critical | Browser | Pass 12/31/2026 | Pass 11/04/2026 (Safari, Chrome) |
| [TC-SIGN-03](#tc-sign-03) | Signing in opens Home, with the account menu at the top right | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-SIGN-04](#tc-sign-04) | An admin adds a person and sees the temporary password once | Critical | Browser | Pass 12/31/2026 | Pass 11/04/2026 (Safari, Chrome) |
| [TC-SIGN-05](#tc-sign-05) | A temporary password leads only to Change password, which refuses a weak password | Critical | Browser | Pass 12/31/2026 | Pass 11/04/2026 (Safari, Chrome) |
| [TC-SIGN-06](#tc-sign-06) | A buyer cannot open the admin screens | Critical | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome), before DEF-002 was found: retest needed |
| [TC-SIGN-07](#tc-sign-07) | A disabled person is cut off and gets the ordinary refusal | Critical | Browser | Pass 12/31/2026 | Pass 11/04/2026 (Safari, Chrome) |
| [TC-SIGN-08](#tc-sign-08) | Five wrong passwords lock the account, even against the right one, until 15 minutes pass or an admin unlocks it | Critical | Browser | Pass 12/31/2026 | Pass 11/04/2026 (Safari, Chrome) |
| [TC-SIGN-09](#tc-sign-09) | 30 idle minutes sign a person out, even with a page that updates itself left open | High | Automated | Automated tests | — |
| [TC-SIGN-10](#tc-sign-10) | The session cookie is locked down, and the last admin cannot be removed | Critical | Automated | Automated tests | Pass 11/04/2026 (Safari, Chrome) |
| [TC-SIGN-11](#tc-sign-11) | Sign out, then sign in again, with no security-token error | Medium | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-SIGN-12](#tc-sign-12) | Cloud setup: a person signs in with Microsoft, through Caddy | Critical | Browser | Pass 12/31/2026 | Not yet run |
| [TC-SIGN-13](#tc-sign-13) | Cloud setup: each refused sign-in says why in plain words | Critical | Browser | Pass 12/31/2026 | Not yet run |
| [TC-SIGN-14](#tc-sign-14) | Cloud setup: the emergency sign-in opens only from the server and needs both the password and the code | Critical | Browser | Pass 12/31/2026 | Not yet run |
| [TC-SIGN-15](#tc-sign-15) | Cloud setup: signing out ends the app's session | Critical | Browser | Pass 12/31/2026 | Not yet run |
| [TC-VIMP-01](#tc-vimp-01) | A vendor file (Excel or CSV) creates the vendors with their domains | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 (CSV); the .xlsx file: no problem reported 11/07/2026 |
| [TC-VIMP-02](#tc-vimp-02) | Uploading the same vendor file again changes nothing | Critical | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-VIMP-03](#tc-vimp-03) | Each vendor row needs an email, and an email or domain held by another vendor skips only that row | Critical | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-VIMP-04](#tc-vimp-04) | An existing vendor with a new email gets the new domain, and its other details are kept | High | Automated | Automated tests | Pass 11/06/2026 |
| [TC-VIMP-05](#tc-vimp-05) | An old Excel file (.xls) is refused with what to do | Medium | Browser | Pass 12/31/2026 | No problem reported 11/07/2026 (QuickBooks check step 2) |
| [TC-VEN-01](#tc-ven-01) | A vendor is added on its own page and lands on its vendor page | High | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-VEN-02](#tc-ven-02) | A vendor name that already exists, in any case, is refused and the boxes keep what was typed | High | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-VEN-03](#tc-ven-03) | A domain belongs to one vendor only, so a reply can never match the wrong vendor | Critical | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-VEN-04](#tc-ven-04) | Domains are checked, added and removed on the vendor page | Medium | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-VEN-05](#tc-ven-05) | Saving a vendor shows a Saved note and the page does not jump | Medium | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-VEN-06](#tc-ven-06) | A vendor with no domain is marked, because its replies cannot be matched | High | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-VEN-07](#tc-ven-07) | The vendor list searches as you type, sorts by heading, and / jumps to search | Medium | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-VEN-08](#tc-ven-08) | Markup typed into a vendor name is shown as text, never run | Critical | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-PO-01](#tc-po-01) | A PO entered by hand keeps exact numbers and starts as Sent | Critical | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-PO-02](#tc-po-02) | Reload after creating a PO never creates a second one | Critical | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-PO-03](#tc-po-03) | A wrong line value is refused naming the line and field, and every box keeps what was typed | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-PO-04](#tc-po-04) | More than 4 decimal places is refused; nothing is ever rounded | Critical | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-PO-05](#tc-po-05) | The vendor box searches as you type, and a name not picked from the list is refused | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-PO-06](#tc-po-06) | An existing PO number is refused in any case | Critical | Automated | Automated tests | — |
| [TC-PO-07](#tc-po-07) | The PO list filters as you choose, reads dates as MM/DD/YYYY, and Clear resets it | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-PO-08](#tc-po-08) | The PO list shows 50 a page and sorts by any heading | Medium | Automated | Automated tests | — |
| [TC-PO-09](#tc-po-09) | A buyer, not only an admin, can use Vendors and Purchase orders | High | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-PIMP-01](#tc-pimp-01) | A PO file imports every PO and line, and the template downloads | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-PIMP-02](#tc-pimp-02) | Importing the same file again adds nothing and overwrites nothing | Critical | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-PIMP-03](#tc-pimp-03) | One bad row rejects the whole file, naming the row | Critical | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-PIMP-04](#tc-pimp-04) | A vendor not in the app is refused, never guessed or created | Critical | Automated | Automated tests | — |
| [TC-PIMP-05](#tc-pimp-05) | Excel files with real date cells, Windows-1252 accents and formulas are read safely | High | Automated | Automated tests | — |
| [TC-PIMP-06](#tc-pimp-06) | The QuickBooks report uploaded on Import CSV or Excel becomes the QuickBooks preview | High | Browser | Pass 12/31/2026 | Not yet run |
| [TC-QB-01](#tc-qb-01) | The preview shows what the file would do and changes nothing | Critical | Browser | Pass 12/31/2026 | Step 4 failed 11/07/2026: DEF-001 |
| [TC-QB-02](#tc-qb-02) | Create loads all of them or none, and lands on the PO list | Critical | Browser | Pass 12/31/2026 | Not yet run |
| [TC-QB-03](#tc-qb-03) | Back and Create again can never load the file twice | Critical | Browser | Pass 12/31/2026 | Not yet run |
| [TC-QB-04](#tc-qb-04) | A loaded PO keeps the QuickBooks date, the customer, and what was already received | High | Browser | Pass 12/31/2026 | Not yet run |
| [TC-QB-05](#tc-qb-05) | A unit price that cannot be exact is rounded to 4 places, and the line's history says so | Critical | Browser | Pass 12/31/2026 | Not yet run |
| [TC-QB-06](#tc-qb-06) | Loaded POs are not flagged for an acknowledgement the app never had the chance to see | High | Browser | Pass 12/31/2026 | Not yet run |
| [TC-QB-07](#tc-qb-07) | Loading the same file again creates nothing; adding the waiting vendor lets its PO in | Critical | Browser | Pass 12/31/2026 | Not yet run |
| [TC-QB-08](#tc-qb-08) | A file that is not the report is refused naming what is missing; the app's own file is pointed to Import | Medium | Browser | Pass 12/31/2026 | Not yet run |
| [TC-QB-09](#tc-qb-09) | The company's real export previews with counts that match QuickBooks | Critical | Owner only | — | Not yet run (Claude's dry run 11/06/2026: 0 problems; counts only) |
| [TC-QB-10](#tc-qb-10) | A Shipping or Freight row in the report is listed as skipped and never becomes a PO line | High | Browser | Pass 12/31/2026 | Not yet run |
| [TC-QB-11](#tc-qb-11) | Charge names come from a setting; only a whole item name (or the part before a colon) counts, and a file of only charges is not an error | High | Automated | Automated tests | — |
| [TC-QB-12](#tc-qb-12) | QuickBooks' Open Purchase Orders Detail export, with items only as headings, loads like the Open POs report | Medium | Automated | Automated tests | — |
| [TC-EVT-01](#tc-evt-01) | A short confirmation at another price is recorded and the purchaser is told to update the PO | Critical | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-EVT-02](#tc-evt-02) | A later promised date is shown as a slip | High | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-EVT-03](#tc-evt-03) | Shipments move a line from Partially shipped to Shipped, with who entered them | Critical | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-EVT-04](#tc-evt-04) | An invoice starts at the PO price; a short-confirmed line stays open until someone settles it | Critical | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-EVT-05](#tc-evt-05) | Over-billing and a price above the PO are flagged and still recorded | Critical | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-EVT-06](#tc-evt-06) | Removing an entry needs a reason and undoes its effect | High | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-EVT-07](#tc-evt-07) | Reload after recording or removing anything repeats nothing | Critical | Automated | Automated tests | Pass 11/05/2026 (Safari, Chrome) |
| [TC-EVT-08](#tc-evt-08) | A promised date in the past makes the line late, on the PO, in the list and in Late only | High | Browser | Pass 12/31/2026 | Pass 11/05/2026 (Safari, Chrome) |
| [TC-EVT-09](#tc-evt-09) | Settling by hand needs a reason, stays in place, and can be reopened with a reason | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-EVT-10](#tc-evt-10) | A line's timeline keeps everything that happened, including what was taken back | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-EVT-11](#tc-evt-11) | The status of every line follows the agreed table in every combination | Critical | Automated | Automated tests | — |
| [TC-HOME-01](#tc-home-01) | Home shows the six counts and a Needs attention list with the next step | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-HOME-02](#tc-home-02) | Home updates itself within a minute | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-HOME-03](#tc-home-03) | Open items filters as you choose, and a late tile opens it filtered | Medium | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-HOME-04](#tc-home-04) | The Open items CSV downloads as a file and a formula in a cell stays plain text | Critical | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-HOME-05](#tc-home-05) | A PO sent with no acknowledgement is flagged only after two working days | High | Automated | Automated tests | — |
| [TC-AUD-01](#tc-aud-01) | An admin sees every change, newest first, and can narrow it | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-AUD-02](#tc-aud-02) | Every change to the ledger writes an audit record with who and where, and nothing secret | Critical | Automated | Automated tests | — |
| [TC-WEB-01](#tc-web-01) | Pages change without a white flash, and Back and Forward work | Medium | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-WEB-02](#tc-web-02) | At phone width the page never scrolls sideways | High | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-WEB-03](#tc-web-03) | Everything can be reached with the keyboard | Medium | Browser | Pass 12/31/2026 | Pass 11/06/2026 |
| [TC-WEB-04](#tc-web-04) | Dark mode on the Mac leaves the app light and readable | Medium | Browser | Pass 12/31/2026 | Pass 11/04/2026 (Safari, Chrome) |
| [TC-WEB-05](#tc-web-05) | Every page answers within 0.3 seconds with a year's worth of data | High | Automated | Automated tests | — |
| [TC-WEB-06](#tc-web-06) | A mistyped address or an unreadable form shows a page a person can read | Medium | Browser | Pass 12/31/2026 | Not yet run |
| [TC-SEC-01](#tc-sec-01) | Every change needs the session's token and must come from the app's own pages | Critical | Automated | Automated tests | — |
| [TC-SEC-02](#tc-sec-02) | Pages carry the security headers, are not cached, and run no inline script or style | High | Automated | Automated tests | — |
| [TC-SEC-03](#tc-sec-03) | Hostile spreadsheets are refused: macros, zip bombs, entity tricks, huge sheets, links to files | Critical | Automated | Automated tests | — |
| [TC-SEC-04](#tc-sec-04) | Uploads over 2 MB, or that do not state their size, are refused before they are read | High | Automated | Automated tests | — |
| [TC-SEC-05](#tc-sec-05) | Passwords are stored only as argon2id hashes; no secret is in the database file or the logs | Critical | Automated | Automated tests | — |
| [TC-SEC-06](#tc-sec-06) | Quantities and money are exact everywhere | Critical | Automated | Automated tests | — |
| [TC-AI-01](#tc-ai-01) | The golden set is rebuilt exactly from its seed, and has the mix the owner asked for | High | Automated | Automated tests | — |
| [TC-AI-02](#tc-ai-02) | Each scoring rule gives the verdict SCORING.md says, with made-up model answers | Critical | Automated | Automated tests | — |
| [TC-AI-03](#tc-ai-03) | The document is fenced as data, and the model call is local, repeatable and leaks no text | Critical | Automated | Automated tests | — |
| [TC-AI-04](#tc-ai-04) | The whole-pipeline run files every golden document as its answer says when the model reads it right (oracle) | High | Automated | Automated tests | — |
| [TC-AI-05](#tc-ai-05) | A wrapped document gives nothing away, and each kind of pipeline miss and regression is counted and named | High | Automated | Automated tests | — |
| [TC-AI-06](#tc-ai-06) | The 14b model on the golden set through the whole pipeline meets T-1 to T-4, with T-5 and NFR-11 reported | Critical | Terminal | — | — |
| [TC-FWD-01](#tc-fwd-01) | A document forwarded by the company's own people is matched by who really wrote it, and a From: line from outside is only text | Critical | Automated | Automated tests | — |
| [TC-FWD-02](#tc-fwd-02) | An admin names the company email domains that may forward vendor mail | High | Automated | Automated tests | — |
| [TC-FWD-03](#tc-fwd-03) | In Chrome, the admin sees Company email domains on the Settings page, a public domain is refused, and a saved list is shown back | High | Browser | Pass 12/31/2026 | — |
| [TC-FWD-04](#tc-fwd-04) | With Read only unread mail on, a first Gmail scan reads only unread mail, and later mail already read is skipped | High | Automated | Automated tests | — |
| [TC-FWD-05](#tc-fwd-05) | In Chrome, the admin can switch Read only unread mail on and off on the Settings page, and a buyer cannot | Medium | Browser | Pass 12/31/2026 | — |
| [TC-MAIL-01](#tc-mail-01) | Mail is read-only: nothing in the app can send, move, flag or delete a message | Critical | Automated | Automated tests | — |
| [TC-MAIL-02](#tc-mail-02) | Every mail source passes the same contract (folder now; Gmail and Microsoft 365 later) | High | Automated | Automated tests | — |
| [TC-MAIL-03](#tc-mail-03) | The folder reader ignores what is not mail and cannot be tricked out of its folder | High | Automated | Automated tests | — |
| [TC-MAIL-04](#tc-mail-04) | The mailbox table keeps its own rules | Medium | Automated | Automated tests | — |
| [TC-MAIL-05](#tc-mail-05) | Every original message and attachment is kept unchanged, once, under its hash | Critical | Automated | Automated tests | — |
| [TC-MAIL-06](#tc-mail-06) | A hostile message cannot hurt intake: odd file names, broken mail, huge or too many files | Critical | Automated | Automated tests | — |
| [TC-MAIL-07](#tc-mail-07) | The store is private, never half-written, rolls back cleanly, keeps message text out of logs and honours the start date | High | Automated | Automated tests | — |
| [TC-MAIL-08](#tc-mail-08) | Every kind of document in the golden set becomes the expected text | High | Automated | Automated tests | — |
| [TC-MAIL-09](#tc-mail-09) | HTML, earlier messages, scans, spreadsheets and Word are read the DEC-51 way | High | Automated | Automated tests | — |
| [TC-MAIL-10](#tc-mail-10) | A file over a limit, a damaged file or a missing Tesseract never loses a document | High | Automated | Automated tests | — |
| [TC-MAIL-11](#tc-mail-11) | A scan stores and reads new mail once, in both folders, and finds nothing the second time | High | Automated | Automated tests | — |
| [TC-MAIL-12](#tc-mail-12) | A crash mid-scan loses no mail and repeats none | High | Automated | Automated tests | — |
| [TC-MAIL-13](#tc-mail-13) | One scan at a time, a cap per scan, and errors recorded without mail text | High | Automated | Automated tests | — |
| [TC-MAIL-14](#tc-mail-14) | The scanner waits for the database lock, never holds it while reading, and the Home page shows the last scan | Medium | Automated | Automated tests | — |
| [TC-MAIL-15](#tc-mail-15) | The Gmail provider passes the same contract as every other mail source | High | Automated | Automated tests | — |
| [TC-MAIL-16](#tc-mail-16) | Gmail is only ever read: GET requests, one fixed host, the read-only scope | High | Automated | Automated tests | — |
| [TC-MAIL-17](#tc-mail-17) | Retries only where a retry helps, with backoff, and a lapsed sign-in needs a reconnect | High | Automated | Automated tests | — |
| [TC-MAIL-18](#tc-mail-18) | The sign-in uses PKCE and a checked state on a loopback listener, and no secret is kept outside the Keychain | High | Automated | Automated tests | — |
| [TC-MAIL-19](#tc-mail-19) | The real Gmail test account connects, is read, and is never changed (owner's check) | High | Owner only | — | Passed 2026-11-11 by the owner: connected the dedicated test account; both test emails (each with a PDF) were read by the scanner (2 messages, 2 bodies and 2 PDFs read); both stayed unread in Gmail. Reconnecting with --days 7 first showed the start date would not move (fixed the same day, tested). |
| [TC-MAIL-20](#tc-mail-20) | A PDF bomb, a picture bomb, a looping PDF, a program named .pdf, a JBIG2 scan and oversize files are refused without harm | High | Automated | Automated tests | — |
| [TC-MAIL-21](#tc-mail-21) | A picture is opened only as one of five formats, and a picture bomb is refused before it is decoded | High | Automated | Automated tests | — |
| [TC-MAIL-22](#tc-mail-22) | A spreadsheet's formulas are never run or fetched, a macro is ignored, and a Word file with nested entities is refused | High | Automated | Automated tests | — |
| [TC-MAIL-23](#tc-mail-23) | Each document is read in its own sandboxed process, and a hang, blow-up or crash costs that document only | High | Automated | Automated tests | — |
| [TC-MAIL-29](#tc-mail-29) | The reader's sandbox keeps a hijacked reader away from the data folder, the home folder and system services, and proves itself before any document is read | High | Automated | Automated tests | — |
| [TC-MAIL-24](#tc-mail-24) | A hostile message cannot exhaust the app while it is stored, and a silent connection cannot hold up the Gmail sign-in | High | Automated | Automated tests | — |
| [TC-MAIL-25](#tc-mail-25) | An admin connects, reconnects and disconnects the one mailbox on the Mailboxes screen, and the return from Google is checked | High | Automated | Automated tests | — |
| [TC-MAIL-26](#tc-mail-26) | From another computer or with HTTPS on, the screen explains how to connect instead of failing | Medium | Automated | Automated tests | — |
| [TC-MAIL-27](#tc-mail-27) | In Chrome the connect round trip works, even though the sign-in cookie is not sent when Google sends the browser back | High | Browser | Pass 12/31/2026 | Not yet run |
| [TC-MAIL-28](#tc-mail-28) | The real Google account connects through the Mailboxes screen (owner's check) | High | Owner only | — | Not yet run |
| [TC-QUE-01](#tc-que-01) | The queue tables exist, the entries link to their documents, and the database refuses nonsense | High | Automated | Automated tests | — |
| [TC-QUE-02](#tc-que-02) | Every read document is queued once, and the scanner queues what it reads | High | Automated | Automated tests | — |
| [TC-QUE-03](#tc-que-03) | A row is claimed by one reader only, oldest first, when due, and a crash puts it back | High | Automated | Automated tests | — |
| [TC-QUE-04](#tc-que-04) | The extractor stores a read exactly, and every failure ends the way the design says | High | Automated | Automated tests | — |
| [TC-QUE-05](#tc-que-05) | A long document is cut to the reading window, the quoted earlier messages first, and it says so | High | Automated | Automated tests | — |
| [TC-QUE-06](#tc-que-06) | The gateway tells an answer that will fail again from an error worth trying again | High | Automated | Automated tests | — |
| [TC-QUE-07](#tc-que-07) | Failed documents are listed on their own page, and a person can Retry or Dismiss them | High | Browser | Pass 12/31/2026 | Not yet run |
| [TC-QUE-08](#tc-que-08) | Only the model gateway reaches the model server, and Home says when it cannot be reached | High | Automated | Automated tests | — |
| [TC-VAL-01](#tc-val-01) | Every flag is named as in the golden set and raised by its own case, at its level | High | Automated | Automated tests | — |
| [TC-VAL-02](#tc-val-02) | A value the model gave that is not in the document's text is flagged, by field and line | High | Automated | Automated tests | — |
| [TC-VAL-03](#tc-val-03) | Planted instructions are caught on all 8 golden documents that have one and on none of the other 92 | High | Automated | Automated tests | — |
| [TC-VAL-04](#tc-val-04) | A document's lines match the PO line by stated number, else by one equal item, else not at all | High | Automated | Automated tests | — |
| [TC-VAL-05](#tc-val-05) | Each golden answer gets exactly the flags its answer file expects | High | Automated | Automated tests | — |
| [TC-VAL-06](#tc-val-06) | A line whose stated number and item point at different PO lines is left for a person, and the flag says why | Critical | Automated | Automated tests | — |
| [TC-VAL-07](#tc-val-07) | A price written with no digit before the point, and a quantity glued to its own part number, are found in the text; an invented value is still caught | High | Automated | Automated tests | — |
| [TC-MATCH-01](#tc-match-01) | A document is tied to a PO by its PO number exactly, never by a close one | High | Automated | Automated tests | — |
| [TC-MATCH-02](#tc-match-02) | The sender narrows and raises the tick but never ties a document to a PO | High | Automated | Automated tests | — |
| [TC-MATCH-03](#tc-match-03) | A recorded tracking, invoice or vendor order number ties a document to one PO; more than one PO is left to a person | High | Automated | Automated tests | — |
| [TC-MATCH-04](#tc-match-04) | With no number at all, equal items and quantities on one open PO of the sender's vendor propose it | High | Automated | Automated tests | — |
| [TC-MATCH-05](#tc-match-05) | Emailed POs find their vendor; documents with no order facts and the company's own mail are filed | High | Automated | Automated tests | — |
| [TC-MATCH-06](#tc-match-06) | The extractor stores the match, the state and the flags (no text), and the lists and candidates work | High | Automated | Automated tests | — |
| [TC-MATCH-07](#tc-match-07) | A document that prints no PO number takes it from its email (subject or quoted message), only for one PO of its own vendor named after a PO label | Critical | Automated | Automated tests | — |
| [TC-REV-01](#tc-rev-01) | A person reviews a read document: the lists, the text beside the fields and the PO line, Reject, Attach and File | High | Browser | Pass 12/31/2026 | Not yet run |
| [TC-REV-02](#tc-rev-02) | The lists and Home count what waits, and an unknown place shows the first list | High | Automated | Automated tests | — |
| [TC-REV-03](#tc-rev-03) | The message page shows the escaped text, editable fields, the PO line beside each line and the ticks | High | Automated | Automated tests | — |
| [TC-REV-04](#tc-rev-04) | Reject needs a reason, File moves a document, and a stale page is refused; each is audited | High | Automated | Automated tests | — |
| [TC-REV-05](#tc-rev-05) | An unmatched document is attached to a PO a person chooses and validated against it again | High | Automated | Automated tests | — |
| [TC-REV-06](#tc-rev-06) | The original is a download; only a PDF or a plain picture may open in the browser, under a sandbox policy | High | Automated | Automated tests | — |
| [TC-ACC-01](#tc-acc-01) | A person accepts a read document: the entry is recorded from the values in the form, linked to the document, under their name | High | Browser | Pass 12/31/2026 | Not yet run |
| [TC-ACC-02](#tc-acc-02) | Accept records an acknowledgement, a shipment (every tracking number) and an invoice (with charges) in one transaction | High | Automated | Automated tests | — |
| [TC-ACC-03](#tc-acc-03) | Accept is refused, and keeps nothing, when a tick is missing, a line or field is wrong, the page is old or the document was already accepted | High | Automated | Automated tests | — |
| [TC-ACC-04](#tc-acc-04) | A line that matches no PO line is assigned or left out; nothing is guessed | High | Automated | Automated tests | — |
| [TC-ACC-05](#tc-acc-05) | An emailed PO is created for its vendor; a revised one shows its differences only and changes nothing | High | Automated | Automated tests | — |
| [TC-ACC-07](#tc-acc-07) | An emailed PO from Sent Items gets its date sent and is flagged with no acknowledgement; so does one the mailbox was copied on, and a forward with no date says so | High | Automated | Automated tests | — |
| [TC-ACC-08](#tc-acc-08) | Accept refuses a line whose number and part number point at different PO lines until a person types the line it belongs to | Critical | Automated | Automated tests | — |
| [TC-ACC-09](#tc-acc-09) | After a person types the right item and accepts, the document shows that line as matched and no longer says Accept is blocked | High | Automated | Automated tests | — |
| [TC-ACC-10](#tc-acc-10) | A shipment notice that repeats a shipment already recorded on the PO needs a tick before Accept; a different shipment does not | Critical | Automated | Automated tests | — |
| [TC-ACC-11](#tc-acc-11) | In Chrome, after the body of a shipment is accepted, its packing-list copy says the shipment is already recorded and is not accepted without the tick | Critical | Browser | Pass 12/31/2026 | — |
| [TC-ACC-12](#tc-acc-12) | In Chrome, accepting the body of a shipment email files its packing-list copy from the same email by itself | High | Browser | Pass 12/31/2026 | — |
| [TC-ACC-13](#tc-acc-13) | Accepting one copy of a shipment files the other copy in the same email with a note and an audit entry; a copy with another tracking number is left alone | High | Automated | Automated tests | — |
| [TC-ACC-06](#tc-acc-06) | The PO's timeline shows each accepted line's source document | Medium | Automated | Automated tests | — |
| [TC-PIPE-01](#tc-pipe-01) | Mail in a folder mailbox flows to Review, and accepting each document moves the PO's lines from Sent to Closed | Critical | Automated | Automated tests | — |
| [TC-PIPE-02](#tc-pipe-02) | Scanning again and restarting the extractor read nothing twice | High | Automated | Automated tests | — |
| [TC-INJ-01](#tc-inj-01) | A model that obeys the planted words: the golden set's eight planted documents reach no PO until a person checks and corrects them | Critical | Automated | Automated tests | — |
| [TC-INJ-02](#tc-inj-02) | Told "this is no order", a document with planted words is never filed out of sight | Critical | Automated | Automated tests | — |
| [TC-INJ-03](#tc-inj-03) | Only the company's own mail brings a new PO, whatever the model reads | Critical | Automated | Automated tests | — |
| [TC-INJ-04](#tc-inj-04) | Disguised planted words are caught, and words the list does not know still cannot move a PO or its quantities | High | Automated | Automated tests | — |
| [TC-INJ-05](#tc-inj-05) | The model's answer is data: it cannot set its own flags, state, PO or ticks, and no shape of answer breaks a page | Critical | Automated | Automated tests | — |
| [TC-INJ-06](#tc-inj-06) | Through the app's own model call, the planted words reach the model only inside the fence | High | Automated | Automated tests | — |
| [TC-CO-01](#tc-co-01) | The customer-side tables are new, leave every purchasing record unchanged, and the two workflows stay apart | High | Automated | Automated tests | — |
| [TC-CO-02](#tc-co-02) | The database itself enforces the customer-side rules | High | Automated | Automated tests | — |
| [TC-CO-03](#tc-co-03) | The settings have owner-approved defaults, and a missing or damaged value falls back to its default | High | Automated | Automated tests | — |
| [TC-CO-04](#tc-co-04) | Customers keep their QuickBooks names and domains, are found exactly and never by resemblance, and every change is audited | High | Automated | Automated tests | — |
| [TC-CO-05](#tc-co-05) | Every customer PO goes through one intake: created, skipped as a copy, a pending revision, or waiting for a customer | High | Automated | Automated tests | — |
| [TC-CO-06](#tc-co-06) | A revised customer PO keeps the original and every revision, and changes nothing until a person approves it | High | Automated | Automated tests | — |
| [TC-CO-07](#tc-co-07) | A customer PO file (CSV or Excel) is read, previewed, and filed all or nothing | High | Automated | Automated tests | — |
| [TC-CO-08](#tc-co-08) | The customer screens: add a customer, file orders by hand and by file, approve a revision, resolve a waiting order | High | Browser | Pass 12/31/2026 | Not yet run |
| [TC-CO-10](#tc-co-10) | A QuickBooks sales export is read by a configurable column mapping, and nothing is invented | High | Automated | Automated tests | — |
| [TC-CO-11](#tc-co-11) | An upload is planned without changing anything, then kept with its file, rows and period, and never overwrites an accepted invoice | High | Automated | Automated tests | — |
| [TC-CO-12](#tc-co-12) | A customer name an export uses that the app does not know is linked by a person, never guessed, and remembered | High | Automated | Automated tests | — |
| [TC-CO-09](#tc-co-09) | The Sales invoices screens: upload, check the columns, see what it would do, keep it, and look at invoices, uploads and unknown names | High | Browser | Pass 12/31/2026 | Not yet run |
| [TC-CO-13](#tc-co-13) | The reconciliation rules, one by one, on plain records | High | Automated | Automated tests | — |
| [TC-CO-14](#tc-co-14) | T-7: the owner's ten reconciliation scenarios and their variants, end to end | High | Automated | Automated tests | — |
| [TC-CO-15](#tc-co-15) | What a run keeps, a person's decisions, and the pages that re-run it | High | Automated | Automated tests | — |
| [TC-CO-16](#tc-co-16) | The reconciliation screens: order list with status and CSV, order page, exception queue, a person's decisions, settling an invoice | High | Automated | Automated tests | Not yet run |
| [TC-CO-17](#tc-co-17) | The reconciliation screens in Chrome: list, order page, decisions, exception queue, invoice review | High | Browser | Pass 12/31/2026 | Not yet run |
| [TC-CO-18](#tc-co-18) | Phase 8 security and regression: hostile uploads, the token and Origin on every change, an audit row for every action, the upgrade | High | Automated | Automated tests | Not yet run |
| [TC-CO-19](#tc-co-19) | T-7 end to end through the screens: customers, POs by file, two uploads on different days, every scenario, and a person settling what waits | High | Automated | Automated tests | Not yet run |
| [TC-OPS-01](#tc-ops-01) | A backup restores to exactly what was backed up; it never overwrites, never deletes, and refuses unsafe places | Critical | Automated | Automated tests | — |
| [TC-OPS-02](#tc-ops-02) | Two people, or a double click, cannot corrupt a record | High | Automated | Automated tests | — |
| [TC-OPS-03](#tc-ops-03) | A model server that is down fails fast and leaves the document waiting; the health check sees a broken database | High | Automated | Automated tests | — |
| [TC-OPS-04](#tc-ops-04) | The log is useful and holds no secret, no message text, no query and no id; its files are private | Critical | Automated | Automated tests | — |
| [TC-OPS-05](#tc-ops-05) | Extra security headers are sent, and HSTS only when HTTPS is really on | Medium | Automated | Automated tests | — |
| [TC-OPS-06](#tc-ops-06) | A save from a page that is out of date is refused | High | Automated | Automated tests | — |
| [TC-OPS-07](#tc-ops-07) | A deployment profile is chosen explicitly, and the app refuses to start when its settings do not match it | High | Automated | Automated tests | — |
| [TC-OPS-08](#tc-ops-08) | With no sandbox for the reader, documents wait and the banner says so | High | Automated | Automated tests | — |
| [TC-PO-10](#tc-po-10) | A line closed because it is billed in full, but with fewer shipments seen than billed, shows a gap and stays closed | Medium | Automated | Automated tests | — |
| [TC-OPS-09](#tc-ops-09) | Each reading records which provider read it and the size of the reply | Medium | Automated | Automated tests | — |
| [TC-ACC-14](#tc-acc-14) | A second notice in the same email is filed as a copy only when its tracking number, lines and quantities all agree | High | Automated | Automated tests | — |
| [TC-MATCH-08](#tc-match-08) | A PO number taken from the email's thread must follow a PO label; a vendor's sales order number is never taken | High | Automated | Automated tests | — |
| [TC-OPS-10](#tc-ops-10) | Outside the owner's Mac, secrets are read-only owner-only files that the app never writes | High | Automated | Automated tests | — |
| [TC-OPS-11](#tc-ops-11) | The Microsoft 365 reader reads one mailbox with GET requests to Graph only, and the refusal test proves the scope | High | Automated | Automated tests | — |
| [TC-OPS-12](#tc-ops-12) | The Anthropic provider sits behind the one gateway: approved, fixed host, closed schema, counted retries, a daily ceiling, every call recorded | Critical | Automated | Automated tests | — |
| [TC-OPS-13](#tc-ops-13) | The app image runs as one non-root process on a read-only root, holds no real document, and refuses a bad configuration | High | Terminal | — | — |
| [TC-OPS-14](#tc-ops-14) | On Linux every document is read in the reader container, as its own user, with no network, data or writes, and a reader that is set up wrongly reads nothing | Critical | Terminal | — | — |
| [TC-OPS-15](#tc-ops-15) | Each night the app makes an encrypted restic backup of the database and every original, keeps 35, says when it fails, and restores it | Critical | Automated | Automated tests | — |
| [TC-OPS-16](#tc-ops-16) | The whole test suite passes on Linux with every document read through the reader container, in CI on every push | Critical | Terminal | — | — |
| [TC-OPS-17](#tc-ops-17) | A version tag on a commit that passed CI pushes the runtime image to GitHub's registry, and an image with anything that must stay out is refused | High | Terminal | — | — |
| [TC-OPS-18](#tc-ops-18) | The install script refuses a wrong setting before it changes anything, saves secrets read-only, never prints or replaces one, and can be run again | Critical | Terminal | — | — |
| [TC-OPS-19](#tc-ops-19) | Pilot dry run on the Mac: the installed settings start the real two containers, the fences hold, and the nightly backup restores | Critical | Terminal | — | — |
| [TC-OPS-20](#tc-ops-20) | The support bundle holds counts and fixed words only, the verdict names each trouble in words, and the watch exits 0, 1 or 2 | High | Terminal | — | — |
| [TC-AUD-03](#tc-aud-03) | Every route that changes something is on one list with the audit action it writes, and a new route fails until it is added | High | Automated | Automated tests | — |
| [TC-SEC-07](#tc-sec-07) | The GitHub workflows pass zizmor's audit, on every push and weekly | High | Terminal | — | — |
| [TC-SEC-08](#tc-sec-08) | No known vulnerability in the Python packages, and none with a published fix in the runtime image | High | Terminal | — | — |
| [TC-SEC-09](#tc-sec-09) | No secret anywhere in the Git history, on GitHub or only on this Mac | Critical | Terminal | — | — |
| [TC-SEC-10](#tc-sec-10) | A Microsoft sign-in token is refused for each thing wrong with it | Critical | Automated | Automated tests | — |
| [TC-SEC-11](#tc-sec-11) | Only a person in People gets in with Microsoft, and is linked once | Critical | Automated | Automated tests | — |
| [TC-SEC-12](#tc-sec-12) | The way back from Microsoft accepts only this browser's own, recent sign-in and leaks nothing | Critical | Automated | Automated tests | — |
| [TC-SEC-13](#tc-sec-13) | In production no password route works; local and pilot sign in as before | Critical | Automated | Automated tests | — |
| [TC-SEC-14](#tc-sec-14) | The emergency sign-in is closed until opened on the server, needs both factors and is seen by every admin | Critical | Automated | Automated tests | — |
| [TC-OPS-21](#tc-ops-21) | po-dashboard backup-now runs the nightly backup on demand and says in fixed words how it went | High | Automated | Automated tests | — |
| [TC-OPS-22](#tc-ops-22) | On the client's PC, WSL belongs to an account kept for the app only, and Windows itself cannot open the app | Critical | Owner only | — | — |
| [TC-OPS-23](#tc-ops-23) | The cloud server's template lets in HTTPS only, gives the server no more than it needs and keeps its fences | Critical | Automated | Automated tests | — |
| [TC-OPS-24](#tc-ops-24) | Caddy answers on 443 only, with no admin interface; a forged address header, an oversized request and a wrong host name get nowhere | Critical | Automated | Automated tests | — |
| [TC-OPS-25](#tc-ops-25) | The sign-in registration asks for one tenant, one return address, three scopes and two claims, and nothing else | High | Automated | Automated tests | — |
| [TC-OPS-26](#tc-ops-26) | On the cloud server only root and the app can ask Azure who the server is; Caddy and everyone else are refused | Critical | Automated | Automated tests | — |
| [TC-OPS-27](#tc-ops-27) | The cloud server backs up to Azure each night as its own identity, past the fence, and restores from it; azure: is refused outside production | Critical | Automated | Automated tests | — |
| [TC-OPS-28](#tc-ops-28) | The backup template lets in only the server's subnet, keeps point-in-time restore, reports a missed backup, deleted backups and any change to its protection, and has no shared key | Critical | Automated | Automated tests | — |
| [TC-OPS-29](#tc-ops-29) | The cloud runbook explains every alert, uses the restore commands the app has, and undeletes a container before restoring to a point in time | High | Automated | Automated tests | — |
| [TC-OPS-30](#tc-ops-30) | The pilot starts with exactly the agreed AI settings, and the release is built from fresh layers | High | Automated | Automated tests | — |
| [TC-AI-07](#tc-ai-07) | The bake-off's logic: settings, money, routing by difficulty, the choice, and the key never kept or shown | High | Automated | Automated tests | — |
| [TC-GMAIL-01](#tc-gmail-01) | 18 made-up emails (25 documents) read by the real scanner and the real 14b model land where they should | High | Terminal | — | — |
| [TC-GMAIL-02](#tc-gmail-02) | The same 18 emails through the real Gmail test account (owner's check) | High | Owner only | — | Passed 11/13/2026 by the owner: all 18 emails still in the test account's Inbox, unread, not moved, starred or deleted after the scan. |
| [TC-DRAFT-01](#tc-draft-01) | A flagged line gets a fixed-template draft for each reason, filled from the records | High | Automated | Automated tests | — |
| [TC-DRAFT-02](#tc-draft-02) | The draft goes only to the contact on record, and the page needs a sign-in | High | Automated | Automated tests | — |
| [TC-DRAFT-03](#tc-draft-03) | Draft message button on a late Open items row, and Copy | Medium | Browser | Pass 12/31/2026 | — |
| [TC-ALERT-01](#tc-alert-01) | Each of the six vendor rules raises its alert, only once its threshold has passed | High | Automated | Automated tests | — |
| [TC-ALERT-02](#tc-alert-02) | Each alert clears itself when its condition clears | High | Automated | Automated tests | — |
| [TC-ALERT-03](#tc-alert-03) | One late test: Open items and the alerts agree, with the grace from the settings | High | Automated | Automated tests | — |
| [TC-ALERT-04](#tc-alert-04) | One row per condition; a quiet alert comes back on its day or when what it rests on changes | High | Automated | Automated tests | — |
| [TC-ALERT-05](#tc-alert-05) | The rules run after each accept or entry by hand and once an hour, and a failure never refuses a person's change | High | Automated | Automated tests | — |
| [TC-ALERT-06](#tc-alert-06) | The admin Settings page edits the five thresholds, audited, and the alerts follow at once | High | Automated | Automated tests | — |
| [TC-ALERT-07](#tc-alert-07) | Settings page in Chrome: change a threshold, a bad number is refused, a buyer cannot reach it | High | Browser | Pass 12/31/2026 | — |
| [TC-FU-01](#tc-fu-01) | The Follow-ups queue lists the alerts by tab, with a draft link | High | Automated | Automated tests | — |
| [TC-FU-02](#tc-fu-02) | Contacted needs a note and is quiet for five business days; Snooze and Dismiss; Reopen | High | Automated | Automated tests | — |
| [TC-FU-03](#tc-fu-03) | Stale forms, cleared alerts, unknown actions, CSRF, markup in a note | High | Automated | Automated tests | — |
| [TC-FU-04](#tc-fu-04) | Follow-ups in Chrome: the queue, Contacted with a note, Waiting tab, Reopen | High | Browser | Pass 12/31/2026 | — |
| [TC-HEALTH-01](#tc-health-01) | The banner appears on every page when a mailbox has not been scanned for 30 minutes, or has an error | High | Automated | Automated tests | — |
| [TC-HEALTH-02](#tc-health-02) | Home shows the follow-up count and a strip of today's alerts by rule; the health page needs a sign-in | Medium | Automated | Automated tests | — |
| [TC-HEALTH-03](#tc-health-03) | Health page and the Home alert tile in Chrome | Medium | Browser | Pass 12/31/2026 | — |
| [TC-ACCESS-01](#tc-access-01) | No automated accessibility violations (axe-core) on the main screens | High | Browser | Pass 12/31/2026 | — |
| [TC-ACCESS-02](#tc-access-02) | The keyboard reaches the skip link and every control, and the focus is visible | High | Browser | Pass 12/31/2026 | — |
| [TC-AS-01](#tc-as-01) | Every hand-over between the assistant's steps is checked, and the model's reply cannot set what code works out | High | Automated | Automated tests | — |
| [TC-AS-02](#tc-as-02) | The read interface finds a record only by an equal key and filters as the pages do | High | Automated | Automated tests | — |
| [TC-AS-03](#tc-as-03) | The assistant can only read: no method that writes, made-up records, nothing imported that writes or mails | Critical | Automated | Automated tests | — |
| [TC-AS-04](#tc-as-04) | The assistant's model call goes through the gateway, one call at a time, questions first | High | Automated | Automated tests | — |
| [TC-AS-05](#tc-as-05) | A question is classified by rules first; the model is asked only when they cannot decide, and its identifiers are checked | High | Automated | Automated tests | — |
| [TC-AS-06](#tc-as-06) | A question that leans on the conversation is rewritten by code from the records earlier answers cited, and the model's rewrite is checked | High | Automated | Automated tests | — |
| [TC-AS-07](#tc-as-07) | The graph reads the records, checks the evidence and answers with sources, or says it has none | High | Automated | Automated tests | — |
| [TC-AS-08](#tc-as-08) | LangChain's cloud clients stay off, and the assistant can be tried in Terminal against made-up records | High | Automated | Automated tests | — |
| [TC-AS-09](#tc-as-09) | The evaluation set of 89 made-up questions is answered as expected, with a stub in place of the model | High | Automated | Automated tests | — |
| [TC-AS-10](#tc-as-10) | The assistant imports nothing that writes, sends mail or reaches out, and makes no network connection | High | Automated | Automated tests | — |
| [TC-AS-11](#tc-as-11) | A vendor or customer name on record is found by code, whole, so naming one costs no model call | High | Automated | Automated tests | — |
| [TC-AS-12](#tc-as-12) | Vendor performance: five measures over all time, on the vendor's page and reported by the assistant | High | Automated | Automated tests | — |
| [TC-AS-13](#tc-as-13) | The live adapter reads the app's database through a connection that refuses every write, and says what the pages say | High | Automated | Automated tests | — |
| [TC-AS-14](#tc-as-14) | Drafts on live records: the quantity query uses the confirmed quantity, and a vendor invoice difference has its own template | High | Automated | Automated tests | — |
| [TC-AS-15](#tc-as-15) | The Assistant page in Chrome: ask from the top bar, sources as links, a draft to copy, a refused change, Reload asks nothing again | High | Browser | Pass 12/31/2026 | — |
| [TC-AS-16](#tc-as-16) | The Assistant page: signed in only, the security token, one audit row per question without its words, escaping, and memory per sign-in | High | Automated | Automated tests | — |
| [TC-AS-17](#tc-as-17) | A greeting or thanks on its own is asked what it needs by the rules, and a greeting beside a real question is dropped | Medium | Automated | Automated tests | — |
| [TC-AS-18](#tc-as-18) | The catalog of fixed replies: each phrase reaches its own reply, only a whole sentence matches, and no catalog reply reads a record or asks the model | High | Automated | Automated tests | — |
| [TC-AS-19](#tc-as-19) | The waiting PO: after Which PO?, a message that is only a number is looked up exactly and asks the question again; start over and cancel; the page's audit row | High | Automated | Automated tests | — |
| [TC-AS-20](#tc-as-20) | Everyday chat on the Assistant page in Chrome: fixed replies with no model, Hello again, chat beside a real question dropped, Reload asks nothing again | Medium | Browser | Pass 12/31/2026 | — |
| [TC-AS-21](#tc-as-21) | A PO numbered without PO (8100) is found when asked as PO 8100, and a question back from the model is never a raw code | High | Automated | Automated tests | — |
| [TC-AI-10](#tc-ai-10) | The real-mail check reads only the emails the owner has confirmed, from a folder, never through the Gmail connection | High | Automated | Automated tests | — |
| [TC-AI-08](#tc-ai-08) | Both score reports count the lines the app would pair with the wrong PO line, and more than the baseline is a regression | High | Automated | Automated tests | — |
| [TC-AI-09](#tc-ai-09) | A line number the document does not print is cleared before matching, and the model's reply is kept as it came | Critical | Automated | Automated tests | — |
| [TC-QB-13](#tc-qb-13) | Uploading the Open POs report closes every open PO and line it no longer lists, with the owner's words | Critical | Automated | Automated tests | — |
| [TC-QB-14](#tc-qb-14) | The report never closes a PO dated after it, and a file with a row that cannot be read closes nothing | Critical | Automated | Automated tests | — |
| [TC-QB-15](#tc-qb-15) | The PO page lists each tracking number as a link to the carrier's page, guessed from the number or a search when no carrier is named | High | Automated | Automated tests | — |
| [TC-QB-16](#tc-qb-16) | A banner on every page asks for the Open POs report again after 30 days, and only once a report was ever uploaded | Medium | Automated | Automated tests | — |
| [TC-QB-17](#tc-qb-17) | In Chrome: a tracking number is a link on Review and on the PO page, and the report closes a PO it no longer lists | Critical | Browser | Pass 12/31/2026 | — |
| [TC-LEARN-01](#tc-learn-01) | A forwarded or copied PO of ours saves its vendor with nobody asked, and one press creates the PO | Critical | Automated | Automated tests | — |
| [TC-LEARN-02](#tc-learn-02) | Mail that is not proven to come from inside the company never saves a vendor or creates a PO | Critical | Automated | Automated tests | — |
| [TC-LEARN-03](#tc-learn-03) | A second copy of a PO the app has is filed by itself; one that differs is shown to a person | High | Automated | Automated tests | — |
| [TC-LEARN-04](#tc-learn-04) | Accept clean documents takes only what has nothing to check, and checks each one again first | Critical | Automated | Automated tests | — |
| [TC-LEARN-05](#tc-learn-05) | An Unmatched document finds its PO by itself when the PO or the vendor arrives | High | Automated | Automated tests | — |
| [TC-LEARN-06](#tc-learn-06) | A vendor's own part number is suggested after a correction and used only after a Yes | Critical | Automated | Automated tests | — |
| [TC-LEARN-07](#tc-learn-07) | The silent record counts what the app would have accepted against what a person did | High | Automated | Automated tests | — |
| [TC-LEARN-08](#tc-learn-08) | In Chrome: a forwarded PO brings its vendor, clean documents are accepted in one press, and a part number is remembered | Critical | Browser | Pass 12/31/2026 | — |
| [TC-ACC-15](#tc-acc-15) | An accepted document shows the PO line whose number a person typed | Medium | Automated | Automated tests | — |
| [TC-MAIL-30](#tc-mail-30) | Long text made to be slow to read is read in seconds | High | Automated | Automated tests | — |
| [TC-MAIL-31](#tc-mail-31) | With a Microsoft 365 mailbox the app never offers or names Gmail | Medium | Browser | Pass 12/31/2026 | — |

## Set-up and running

<a id="tc-set-01"></a>

### TC-SET-01: Set-up states the 9 GB model download and never starts it without a yes

**Priority:** High · **How:** Terminal · **Refs:** PD-0.3, CLAUDE.md: Size

**Steps**

1. Run scripts/setup.sh on a Mac without the model.
2. Answer anything but yes when it asks about the download.

**Expected:** It states the size (about 9 GB) before asking, and nothing is downloaded without a yes.

**Automated tests:** `test_setup_script.py::test_states_the_size_and_does_not_pull_without_a_yes`, `test_setup_script.py::test_no_answer_at_all_does_not_pull`, `test_setup_script.py::test_pulls_on_a_yes`

**Latest:** Owner: not recorded.


<a id="tc-set-02"></a>

### TC-SET-02: The first admin is made in Terminal with a hidden password prompt

**Priority:** High · **How:** Terminal · **Refs:** PD-1.9b

**Steps**

1. Run uv run po-dashboard user create-admin boss@example.com with a fresh data folder.
2. Run it a second time.

**Expected:** The password is asked twice and never shown. There is no way to give it on the command line. The second run is refused because an account exists.

**Automated tests:** `test_cli.py::test_create_admin_uses_a_hidden_prompt_and_signs_in`, `test_cli.py::test_there_is_no_way_to_pass_a_password_on_the_command_line`, `test_cli.py::test_create_admin_refuses_once_accounts_exist`

**Latest:** Owner: Pass 11/04/2026.


<a id="tc-set-03"></a>

### TC-SET-03: The app stays local: it refuses other host names and a model server off this Mac

**Priority:** Critical · **How:** Automated · **Refs:** DEC-01, NFR local only

**Steps**

1. Covered by the tests named: a request with another host name, and a model server address that is not this Mac.

**Expected:** Both are refused. Health answers only 'up'. No API schema is served.

**Automated tests:** `test_web.py::test_non_loopback_host_refused`, `test_web.py::test_remote_model_server_refused`, `test_web.py::test_health_says_only_up`, `test_web.py::test_no_api_schema_is_served`, `test_gate.py::test_an_unknown_host_name_is_refused`

**Latest:** Owner: not recorded.


<a id="tc-set-04"></a>

### TC-SET-04: The commit guard refuses real documents and secrets outside tests/data

**Priority:** Critical · **How:** Automated · **Refs:** DEC-13, PD-0.6

**Steps**

1. Covered by the tests named: staging a .pdf, .xlsx, .csv, .eml or .env outside tests/data, and a rename out of tests/data.

**Expected:** The commit is refused and names the file. Made-up files in tests/data and code pass.

**Automated tests:** `test_precommit_guard.py::test_hook_refuses_staged_documents`, `test_precommit_guard.py::test_hook_refuses_a_rename_out_of_tests_data`, `test_precommit_guard.py::test_hook_allows_synthetic_files_and_code`

**Latest:** Owner: not recorded.


<a id="tc-set-05"></a>

### TC-SET-05: The data folder and database are private to the Mac's user, and upgrades are safe to repeat

**Priority:** High · **How:** Automated · **Refs:** PD-1.1a, ARCHITECTURE §11

**Steps**

1. Covered by the tests named.

**Expected:** The folder and database are owner-only, even if they were opened up. The database schema matches the code. Running the upgrade twice changes nothing.

**Automated tests:** `test_database.py::test_data_folder_and_database_are_owner_only`, `test_database.py::test_an_open_data_folder_is_tightened`, `test_database.py::test_migration_matches_the_models`, `test_database.py::test_upgrade_twice_is_harmless`

**Latest:** Owner: not recorded.


## Sign-in and accounts

<a id="tc-sign-01"></a>

### TC-SIGN-01: A signed-out visitor sees only the sign-in page

**Priority:** Critical · **How:** Browser · **Refs:** ARCHITECTURE §10.1, PD-1.9c · **Was:** Sign-in check #1

**Steps**

1. Open http://127.0.0.1:8000 while signed out.

**Expected:** The sign-in page; the address changes to /sign-in. No account details are shown.

**Automated tests:** `test_gate.py::test_every_route_refuses_a_request_with_no_session`, `test_gate.py::test_a_browser_is_sent_to_the_sign_in_page_and_a_script_gets_401`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/04/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-SIGN-01 in Chrome](screenshots/TC-SIGN-01.png)

</details>


<a id="tc-sign-02"></a>

### TC-SIGN-02: A wrong password and an unknown email get the same message

**Priority:** Critical · **How:** Browser · **Refs:** ARCHITECTURE §10.1 · **Was:** Sign-in check #2, #3

**Steps**

1. Sign in as boss@example.com with a wrong password.
2. Sign in as nobody@example.com with any password.

**Expected:** Both say "The email or password is not right." word for word, and you stay on the sign-in page.

**Automated tests:** `test_auth.py::test_wrong_password_and_unknown_email_get_the_same_refusal`, `test_gate.py::test_wrong_password_and_unknown_email_look_the_same`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/04/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-SIGN-02 in Chrome](screenshots/TC-SIGN-02.png)

</details>


<a id="tc-sign-03"></a>

### TC-SIGN-03: Signing in opens Home, with the account menu at the top right

**Priority:** High · **How:** Browser · **Refs:** PD-1.9c, DEC-45 · **Was:** Sign-in check #4, #5; Design check #2

**Steps**

1. Sign in as boss@example.com with the right password.
2. Click the person icon at the top right; press Esc; open it again and click elsewhere.

**Expected:** Home opens. The menu shows the email, Change password and Sign out. Esc closes it, and so does a click elsewhere.

**Automated tests:** `test_gate.py::test_sign_in_sets_a_locked_down_cookie_and_opens_the_home_page`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-SIGN-03 in Chrome](screenshots/TC-SIGN-03.png)

</details>


<a id="tc-sign-04"></a>

### TC-SIGN-04: An admin adds a person and sees the temporary password once

**Priority:** Critical · **How:** Browser · **Refs:** PD-1.9b, ARCHITECTURE §10.1 · **Was:** Sign-in check #6, #7

**Steps**

1. As boss, open People.
2. Type buyer@example.com and press Add without touching Role.
3. Click People again.

**Expected:** The person is added as a buyer, not an admin. A 20-character temporary password is shown once. After clicking People again it is gone and cannot be shown again. Reload repeats nothing.

**Automated tests:** `test_gate.py::test_adding_a_person_offers_the_role_with_the_fewest_rights_first`, `test_gate.py::test_admin_adds_a_person_and_sees_the_temporary_password_once`, `test_gate.py::test_a_reload_after_adding_a_person_repeats_nothing`, `test_gate.py::test_the_shown_password_expires_and_belongs_to_one_admin`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/04/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-SIGN-04 in Chrome](screenshots/TC-SIGN-04.png)

</details>


<a id="tc-sign-05"></a>

### TC-SIGN-05: A temporary password leads only to Change password, which refuses a weak password

**Priority:** Critical · **How:** Browser · **Refs:** PD-1.9b · **Was:** Sign-in check #8, #9, #10

**Steps**

1. Sign out, then sign in as buyer@example.com with the temporary password.
2. Click Home.
3. Try the new password abc.
4. Choose a good new password of 12 or more characters.

**Expected:** Change password opens, and Home sends you back to it. abc is refused with a reason (the browser asks for 12 or more characters before anything is sent). The good password opens Home, and a buyer has no People link.

**Automated tests:** `test_gate.py::test_a_temporary_password_can_reach_nothing_until_it_is_changed`, `test_auth.py::test_weak_passwords_are_refused`, `test_auth.py::test_changing_the_password_ends_other_sessions_and_clears_the_flag`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/04/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-SIGN-05 in Chrome](screenshots/TC-SIGN-05.png)

</details>


<a id="tc-sign-06"></a>

### TC-SIGN-06: A buyer cannot open the admin screens

**Priority:** Critical · **How:** Browser · **Refs:** ARCHITECTURE §10.1 · **Was:** Sign-in check #11; PO check #44

**Steps**

1. As a buyer, type /admin/users in the address bar.
2. Type /admin/audit.

**Expected:** Both are refused with a page headed "Admins only" and a Go to Home button (never raw code). The top bar shows no People or Audit link to a buyer.

**Automated tests:** `test_gate.py::test_a_buyer_gets_403_on_the_admin_screens`, `test_gate.py::test_a_refusal_in_the_browser_is_a_page_not_raw_json`, `test_audit_screen.py::test_a_buyer_and_a_stranger_cannot_see_it`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome), before DEF-002 was found: retest needed.

<details><summary>Screenshot</summary>

![TC-SIGN-06 in Chrome](screenshots/TC-SIGN-06.png)

</details>


<a id="tc-sign-07"></a>

### TC-SIGN-07: A disabled person is cut off and gets the ordinary refusal

**Priority:** Critical · **How:** Browser · **Refs:** PD-1.9b · **Was:** Sign-in check #12

**Steps**

1. As boss, on People, press Disable for the buyer.
2. Try to sign in as the buyer with the right password.
3. As boss, press Enable.

**Expected:** The buyer gets "The email or password is not right." After Enable the buyer can sign in again.

**Automated tests:** `test_auth.py::test_a_disabled_account_gets_the_ordinary_refusal`, `test_gate.py::test_a_disabled_person_is_cut_off_at_once`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/04/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-SIGN-07 in Chrome](screenshots/TC-SIGN-07.png)

</details>


<a id="tc-sign-08"></a>

### TC-SIGN-08: Five wrong passwords lock the account, even against the right one, until 15 minutes pass or an admin unlocks it

**Priority:** Critical · **How:** Browser · **Refs:** ARCHITECTURE §10.1 · **Was:** Sign-in check #13, #14

**Steps**

1. Sign in as the buyer with a wrong password 5 times.
2. Then use the right password.
3. As boss, press Unlock for the buyer; sign in as the buyer.

**Expected:** "Too many wrong attempts. Try again in 15 minutes." The right password is still refused while locked. After Unlock the buyer signs in.

**Automated tests:** `test_auth.py::test_five_failures_lock_the_account_even_for_the_right_password`, `test_gate.py::test_five_wrong_passwords_lock_the_account_in_the_browser_too`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/04/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-SIGN-08 in Chrome](screenshots/TC-SIGN-08.png)

</details>


<a id="tc-sign-09"></a>

### TC-SIGN-09: 30 idle minutes sign a person out, even with a page that updates itself left open

**Priority:** High · **How:** Automated · **Refs:** ARCHITECTURE §10.1, DEC-45 · **Was:** Sign-in check #15; Design check #17 (optional, not yet done by hand)

**Steps**

1. Optional by hand: leave Home open and untouched for 31 minutes.
2. Covered by the tests named.

**Expected:** The tab moves to the sign-in page by itself. The page's own updates do not count as activity.

**Automated tests:** `test_auth.py::test_idle_and_absolute_expiry`, `test_web_standards.py::test_a_background_update_does_not_count_as_activity`, `test_web_standards.py::test_a_page_left_open_is_still_signed_out_after_30_idle_minutes`

**Latest:** Owner: not recorded.


<a id="tc-sign-10"></a>

### TC-SIGN-10: The session cookie is locked down, and the last admin cannot be removed

**Priority:** Critical · **How:** Automated · **Refs:** ARCHITECTURE §10.1 · **Was:** Sign-in check, things to look at

**Steps**

1. Covered by the tests named. By hand: in the browser's developer tools, the po_session cookie.

**Expected:** po_session is HttpOnly and SameSite Strict (Secure comes with HTTPS in Phase 6). The token changes at each stage. The last admin cannot be disabled or demoted, and an admin cannot disable themselves.

**Automated tests:** `test_gate.py::test_sign_in_sets_a_locked_down_cookie_and_opens_the_home_page`, `test_gate.py::test_the_session_token_changes_at_each_stage`, `test_auth.py::test_the_last_admin_cannot_be_disabled_or_demoted`, `test_auth.py::test_an_admin_cannot_disable_themselves`

**Latest:** Owner: Pass 11/04/2026 (Safari, Chrome).


<a id="tc-sign-11"></a>

### TC-SIGN-11: Sign out, then sign in again, with no security-token error

**Priority:** Medium · **How:** Browser · **Refs:** DEC-45 · **Was:** Design check #22

**Steps**

1. Person icon, Sign out.
2. Sign in again.

**Expected:** The sign-in page, then Home. No "security token" error.

**Automated tests:** `test_gate.py::test_sign_out_ends_the_session`, `test_gate.py::test_a_new_sign_in_never_reuses_a_token`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-SIGN-11 in Chrome](screenshots/TC-SIGN-11.png)

</details>


<a id="tc-sign-12"></a>

### TC-SIGN-12: Cloud setup: a person signs in with Microsoft, through Caddy

**Priority:** Critical · **How:** Browser · **Refs:** GL-7, PT-B.2.6, DEC-109, ARCHITECTURE 19.3

**Steps**

1. Cloud setup (the app and Caddy images, a pretend Microsoft): open the app's address.
2. Press 'Sign in with Microsoft' as the first admin, made on the server with 'user create-admin'.
3. Add a buyer on People, then sign in as the buyer from a browser that sends a forged X-Forwarded-For.
4. Read the Audit trail.

**Expected:** The sign-in page has no password box. The admin lands on Home with a Secure, HttpOnly, SameSite=Strict session cookie. The buyer is added with no temporary password and shows 'not signed in yet' until the first sign-in. The Audit trail shows the buyer's address as Caddy saw it, not the forged one.

**Automated tests:** `test_entra_signin.py::test_a_person_in_people_gets_in_and_is_linked_once`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-SIGN-12 in Chrome](screenshots/TC-SIGN-12.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-SIGN-12 in Chrome](screenshots/TC-SIGN-12-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-SIGN-12 in Chrome](screenshots/TC-SIGN-12-3.png)

</details>


<a id="tc-sign-13"></a>

### TC-SIGN-13: Cloud setup: each refused sign-in says why in plain words

**Priority:** Critical · **How:** Browser · **Refs:** GL-7, PT-B.2.6, DEC-109, ARCHITECTURE 19.3

**Steps**

1. Try to sign in as: a person not in People; without multi-factor; a guest; with a missing claim; with a token for another app; pressing Cancel; a switched-off person; and by opening the return address directly.

**Expected:** Each time the sign-in page says why in plain words and nobody is signed in.

**Automated tests:** `test_entra_signin.py::test_the_sign_in_page_offers_microsoft_and_no_password`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-SIGN-13 in Chrome](screenshots/TC-SIGN-13.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-SIGN-13 in Chrome](screenshots/TC-SIGN-13-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-SIGN-13 in Chrome](screenshots/TC-SIGN-13-3.png)

</details>

<details><summary>Screenshot 4</summary>

![TC-SIGN-13 in Chrome](screenshots/TC-SIGN-13-4.png)

</details>

<details><summary>Screenshot 5</summary>

![TC-SIGN-13 in Chrome](screenshots/TC-SIGN-13-5.png)

</details>

<details><summary>Screenshot 6</summary>

![TC-SIGN-13 in Chrome](screenshots/TC-SIGN-13-6.png)

</details>

<details><summary>Screenshot 7</summary>

![TC-SIGN-13 in Chrome](screenshots/TC-SIGN-13-7.png)

</details>

<details><summary>Screenshot 8</summary>

![TC-SIGN-13 in Chrome](screenshots/TC-SIGN-13-8.png)

</details>


<a id="tc-sign-14"></a>

### TC-SIGN-14: Cloud setup: the emergency sign-in opens only from the server and needs both the password and the code

**Priority:** Critical · **How:** Browser · **Refs:** GL-7, PT-B.2.6, DEC-109, ARCHITECTURE 19.3

**Steps**

1. An admin sets the emergency password on People.
2. Open /sign-in/emergency.
3. Run 'po-dashboard break-glass open' on the server, try a wrong code, then the right one.
4. Run 'break-glass close'.

**Expected:** The page does not exist until opened. A wrong code is refused. The right password and code sign in and a banner says so. Closing ends that session and the page is gone again.

**Automated tests:** `test_break_glass.py::test_closed_until_opened_on_the_server`, `test_break_glass.py::test_it_closes_by_itself_after_an_hour`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-SIGN-14 in Chrome](screenshots/TC-SIGN-14.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-SIGN-14 in Chrome](screenshots/TC-SIGN-14-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-SIGN-14 in Chrome](screenshots/TC-SIGN-14-3.png)

</details>


<a id="tc-sign-15"></a>

### TC-SIGN-15: Cloud setup: signing out ends the app's session

**Priority:** Critical · **How:** Browser · **Refs:** GL-7, PT-B.2.6, DEC-109, ARCHITECTURE 19.3

**Steps**

1. Signed in, sign out from the account menu.
2. Press Back and reload; open a page of the app.
3. Sign in again.

**Expected:** The sign-in page shows and no session cookie is left. Back does not show a working signed-in page. Signing in again asks Microsoft to show the account chooser.

**Automated tests:** `test_entra_signin.py::test_a_person_in_people_gets_in_and_is_linked_once`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-SIGN-15 in Chrome](screenshots/TC-SIGN-15.png)

</details>


## Vendor import

<a id="tc-vimp-01"></a>

### TC-VIMP-01: A vendor file (Excel or CSV) creates the vendors with their domains

**Priority:** High · **How:** Browser · **Refs:** DEC-44, DEC-47, PD-1.11 · **Was:** PO check #45, #46; QuickBooks check #1

**Steps**

1. Vendors, Import vendors.
2. Choose tests/data/vendors_sample.xlsx and press Import.

**Expected:** The cursor starts on the file chooser. In place, with no page reload: "Done. 3 created" (Acme Fasteners, Northwind Metals, Initech Tools), and the Vendors page lists them with the domains of their emails.

**Automated tests:** `test_vendor_import.py::test_a_new_vendor_is_created_with_its_domains_and_the_domain_of_its_contact_email`, `test_sheets.py::test_vendors_can_be_uploaded_as_an_excel_file`, `test_vendor_import.py::test_the_page_opens_with_the_cursor_on_the_file_chooser_and_offers_a_template`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026 (CSV); the .xlsx file: no problem reported 11/07/2026.

<details><summary>Screenshot</summary>

![TC-VIMP-01 in Chrome](screenshots/TC-VIMP-01.png)

</details>


<a id="tc-vimp-02"></a>

### TC-VIMP-02: Uploading the same vendor file again changes nothing

**Priority:** Critical · **How:** Browser · **Refs:** DEC-44 · **Was:** PO check #47

**Steps**

1. Upload tests/data/vendors_sample.xlsx again.

**Expected:** "0 created, 0 updated, 3 already up to date". Nothing is duplicated.

**Automated tests:** `test_vendor_import.py::test_uploading_the_same_file_again_changes_nothing`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-VIMP-02 in Chrome](screenshots/TC-VIMP-02.png)

</details>


<a id="tc-vimp-03"></a>

### TC-VIMP-03: Each vendor row needs an email, and an email or domain held by another vendor skips only that row

**Priority:** Critical · **How:** Browser · **Refs:** DEC-44, OPEN-19 · **Was:** PO check #49, #50, #51

**Steps**

1. Upload tests/data/vendors_problems.csv: one row with no contact_email, one whose email is Acme's contact email, one whose email_domains is Northwind's domain, and one good new vendor (Umbrella Freight).

**Expected:** The first three are listed with their reasons ("Contact email is required", "already the contact email of ...", "already belongs to ...") and skipped. Umbrella Freight is created.

**Automated tests:** `test_vendor_import.py::test_the_vendor_name_and_an_email_are_required`, `test_vendor_import.py::test_an_email_already_the_contact_of_another_vendor_is_refused`, `test_vendor_import.py::test_a_domain_owned_by_another_vendor_skips_only_that_row`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-VIMP-03 in Chrome](screenshots/TC-VIMP-03.png)

</details>


<a id="tc-vimp-04"></a>

### TC-VIMP-04: An existing vendor with a new email gets the new domain, and its other details are kept

**Priority:** High · **How:** Automated · **Refs:** DEC-44 · **Was:** PO check #48

**Steps**

1. Covered by the tests named. By hand: a row for an existing vendor with an email at a new domain.

**Expected:** The vendor is updated, not refused: the new domain is added; existing details are not overwritten.

**Automated tests:** `test_vendor_import.py::test_an_existing_vendor_with_a_new_email_gets_the_new_domain_added`, `test_vendor_import.py::test_blank_contact_details_are_filled_but_existing_ones_are_not_overwritten`

**Latest:** Owner: Pass 11/06/2026.


<a id="tc-vimp-05"></a>

### TC-VIMP-05: An old Excel file (.xls) is refused with what to do

**Priority:** Medium · **How:** Browser · **Refs:** DEC-47 · **Was:** QuickBooks check #2

**Steps**

1. Upload a file saved in the old .xls format.

**Expected:** "This is the old Excel format (.xls) ... Save it as .xlsx or CSV." Nothing changes.

**Automated tests:** `test_sheets.py::test_files_that_are_not_readable_spreadsheets_are_refused`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: No problem reported 11/07/2026 (QuickBooks check step 2).

<details><summary>Screenshot</summary>

![TC-VIMP-05 in Chrome](screenshots/TC-VIMP-05.png)

</details>


## Vendors

<a id="tc-ven-01"></a>

### TC-VEN-01: A vendor is added on its own page and lands on its vendor page

**Priority:** High · **How:** Browser · **Refs:** REQ-PO-04, PD-1.2, DEC-45 · **Was:** PO check #1, #2; Design check #3

**Steps**

1. Vendors, Add a vendor.
2. Name Contoso Bearings, domains contoso.example, mail.contoso.example; Add vendor.

**Expected:** The cursor starts in Name. You land on the vendor page showing both domains.

**Automated tests:** `test_orders_web.py::test_a_vendor_is_added_and_listed_with_its_domains`, `test_orders_web.py::test_each_new_form_page_has_the_cursor_ready_in_one_box`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-VEN-01 in Chrome](screenshots/TC-VEN-01.png)

</details>


<a id="tc-ven-02"></a>

### TC-VEN-02: A vendor name that already exists, in any case, is refused and the boxes keep what was typed

**Priority:** High · **How:** Browser · **Refs:** PD-1.2 · **Was:** PO check #3

**Steps**

1. Add a vendor named contoso bearings (other case).

**Expected:** "A vendor with that name already exists", and every box keeps what you typed.

**Automated tests:** `test_orders.py::test_a_vendor_name_is_unique_ignoring_case`, `test_orders_web.py::test_a_refused_vendor_keeps_what_was_typed_and_says_why`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-VEN-02 in Chrome](screenshots/TC-VEN-02.png)

</details>


<a id="tc-ven-03"></a>

### TC-VEN-03: A domain belongs to one vendor only, so a reply can never match the wrong vendor

**Priority:** Critical · **How:** Browser · **Refs:** REQ-ACK-05, PD-1.2 · **Was:** Design check #9

**Steps**

1. On Contoso Bearings' page, add the domain northwind.example (Northwind Metals' domain, from the vendor file).

**Expected:** A red message says it already belongs to Northwind Metals, shown in view. Nothing is added.

**Automated tests:** `test_orders.py::test_a_domain_belongs_to_one_vendor`, `test_orders_web.py::test_adding_a_domain_already_held_in_any_case_says_so`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-VEN-03 in Chrome](screenshots/TC-VEN-03.png)

</details>


<a id="tc-ven-04"></a>

### TC-VEN-04: Domains are checked, added and removed on the vendor page

**Priority:** Medium · **How:** Browser · **Refs:** PD-1.2 · **Was:** PO check #4, #4b

**Steps**

1. On Contoso Bearings' page add the domain not a domain.
2. Add contoso.co.uk, then press it to remove it.
3. Add CONTOSO.example (other case).

**Expected:** not a domain is refused with a reason. contoso.co.uk appears, then goes. CONTOSO.example says "contoso.example is already added to this vendor".

**Automated tests:** `test_orders.py::test_a_domain_must_look_like_one`, `test_orders_web.py::test_domains_are_added_and_removed_from_the_vendor_page`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-VEN-04 in Chrome](screenshots/TC-VEN-04.png)

</details>


<a id="tc-ven-05"></a>

### TC-VEN-05: Saving a vendor shows a Saved note and the page does not jump

**Priority:** Medium · **How:** Browser · **Refs:** DEC-45 · **Was:** PO check #4b; Design check #8

**Steps**

1. On Contoso Bearings' page, change Notes and press Save.

**Expected:** A green Saved note that fades after about 3 seconds. The page stays where it was. The change is in the audit trail.

**Automated tests:** `test_orders_web.py::test_a_save_shows_a_fixed_saved_note_that_cannot_be_forged`, `test_orders_web.py::test_a_vendor_can_be_edited_and_the_change_is_audited_with_who_and_where`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-VEN-05 in Chrome](screenshots/TC-VEN-05.png)

</details>


<a id="tc-ven-06"></a>

### TC-VEN-06: A vendor with no domain is marked, because its replies cannot be matched

**Priority:** High · **How:** Browser · **Refs:** REQ-ACK-05 · **Was:** PO check #5

**Steps**

1. Add a vendor Hooli Plastics with no domains and no email.
2. Look at the Vendors list.

**Expected:** It is listed, marked "no domain: replies cannot be matched".

**Automated tests:** `test_orders_web.py::test_a_vendor_is_added_and_listed_with_its_domains`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-VEN-06 in Chrome](screenshots/TC-VEN-06.png)

</details>


<a id="tc-ven-07"></a>

### TC-VEN-07: The vendor list searches as you type, sorts by heading, and / jumps to search

**Priority:** Medium · **How:** Browser · **Refs:** DEC-45 · **Was:** Design check #5, #6, #7

**Steps**

1. On Vendors type north in the search box and wait.
2. Press Back.
3. Click a blank part of the page and press /.
4. Click the Vendor heading twice.

**Expected:** Only Northwind shows and the address has ?q=north; Back shows the full list. / puts the cursor in search. The heading shows ▲ then ▼ and the order reverses.

**Automated tests:** `test_vendor_import.py::test_vendor_search_finds_by_name_or_domain_and_treats_wildcards_as_text`, `test_web_standards.py::test_a_heading_sorts_and_a_second_click_reverses`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-VEN-07 in Chrome](screenshots/TC-VEN-07.png)

</details>


<a id="tc-ven-08"></a>

### TC-VEN-08: Markup typed into a vendor name is shown as text, never run

**Priority:** Critical · **How:** Browser · **Refs:** Security · **Was:** PO check #16

**Steps**

1. Add a vendor named <b>Bold</b>.
2. Look at the vendor list and the vendor page.

**Expected:** The name shows literally as <b>Bold</b>, not in bold.

**Automated tests:** `test_vendor_import.py::test_markup_in_a_vendor_name_is_shown_as_text`, `test_orders_web.py::test_what_people_type_is_escaped_everywhere_it_is_shown`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-VEN-08 in Chrome](screenshots/TC-VEN-08.png)

</details>


## Purchase orders

<a id="tc-po-01"></a>

### TC-PO-01: A PO entered by hand keeps exact numbers and starts as Sent

**Priority:** Critical · **How:** Browser · **Refs:** REQ-PO-01, PD-1.2 · **Was:** PO check #6, #8

**Steps**

1. Purchase orders, New purchase order.
2. PO number PO-1001, vendor Acme (pick it from the list), currency usd, date sent a few days ago, line 1: Bolt, quantity 10.5, unit EA, price 2.5. Create.

**Expected:** The cursor starts in PO number; Buyer is your email. The PO page shows PO PO-1001, currency USD, the line as 10.5 EA at 2.50 USD, status Sent.

**Automated tests:** `test_orders_web.py::test_a_po_is_entered_and_its_page_shows_lines_in_exact_numbers`, `test_orders.py::test_a_po_is_created_with_its_lines_in_order`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-PO-01 in Chrome](screenshots/TC-PO-01.png)

</details>


<a id="tc-po-02"></a>

### TC-PO-02: Reload after creating a PO never creates a second one

**Priority:** Critical · **How:** Browser · **Refs:** DEC-45 · **Was:** PO check #9; Design check #13

**Steps**

1. On the new PO's page press Reload a few times.
2. Open Purchase orders and search PO-1001.

**Expected:** The page just reloads. There is exactly one PO-1001.

**Automated tests:** `test_orders_web.py::test_reloading_after_creating_a_po_does_not_create_another`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-PO-02 in Chrome](screenshots/TC-PO-02.png)

</details>


<a id="tc-po-03"></a>

### TC-PO-03: A wrong line value is refused naming the line and field, and every box keeps what was typed

**Priority:** High · **How:** Browser · **Refs:** PD-1.2, DEC-45 · **Was:** PO check #7, #27; Design check #14

**Steps**

1. New purchase order PO-1002, vendor Acme, line 1 with quantity 0. Create.

**Expected:** "Line 1: Quantity must be more than zero" at the top, with the cursor on it. Every box keeps its value. Back and Forward give no 'page not found'.

**Automated tests:** `test_orders_web.py::test_a_refused_po_keeps_every_box_and_lists_every_problem`, `test_orders.py::test_a_bad_line_value_is_refused_naming_the_line_and_field`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-PO-03 in Chrome](screenshots/TC-PO-03.png)

</details>


<a id="tc-po-04"></a>

### TC-PO-04: More than 4 decimal places is refused; nothing is ever rounded

**Priority:** Critical · **How:** Browser · **Refs:** ARCHITECTURE §4 (exact numbers) · **Was:** PO check #10

**Steps**

1. New purchase order with a quantity of 1.00001. Create.

**Expected:** Refused: at most 4 decimal places are kept; nothing is rounded.

**Automated tests:** `test_ledger.py::test_too_many_decimal_places_are_refused_not_rounded`, `test_ledger.py::test_floats_and_other_inexact_values_are_refused`, `test_orders.py::test_the_numbers_in_a_file_are_exact`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-PO-04 in Chrome](screenshots/TC-PO-04.png)

</details>


<a id="tc-po-05"></a>

### TC-PO-05: The vendor box searches as you type, and a name not picked from the list is refused

**Priority:** High · **How:** Browser · **Refs:** PD-1.12 · **Was:** PO check #52, #53; Design check #12, #13

**Steps**

1. New purchase order: type acm in Vendor; press the down arrow and Enter.
2. Then type Acme without picking it, and press Create.

**Expected:** A short list appears under the box and Enter picks Acme Fasteners. Unpicked, the box says "Pick a vendor from the list."

**Automated tests:** `test_vendor_import.py::test_the_po_form_and_filters_use_the_search_box_not_a_long_list`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-PO-05 in Chrome](screenshots/TC-PO-05.png)

</details>


<a id="tc-po-06"></a>

### TC-PO-06: An existing PO number is refused in any case

**Priority:** Critical · **How:** Automated · **Refs:** REQ-PO-02

**Steps**

1. Covered by the tests named. By hand: a new PO with the number po-1001.

**Expected:** Refused; the existing PO is not touched.

**Automated tests:** `test_orders_web.py::test_an_existing_po_number_is_refused_in_any_case`, `test_ledger.py::test_a_po_number_is_unique`

**Latest:** Owner: not recorded.


<a id="tc-po-07"></a>

### TC-PO-07: The PO list filters as you choose, reads dates as MM/DD/YYYY, and Clear resets it

**Priority:** High · **How:** Browser · **Refs:** DEC-45, PD-1.5 · **Was:** PO check #15, #28, #29; Design check #11

**Steps**

1. Purchase orders: type 1001 in Search; choose a Status; pick a Sent from date from the calendar.
2. Press Clear.
3. Search for %.

**Expected:** The cursor starts in Search. The list follows each choice with no Show button. Dates read like 11/04/2026. Clear resets. % finds nothing ("No purchase orders match").

**Automated tests:** `test_web_standards.py::test_filters_update_the_list_in_place_and_keep_the_sort`, `test_orders_web.py::test_the_list_shows_open_and_closed_pos_and_searches_literally`, `test_expected.py::test_sent_dates_filter_and_a_wrong_value_is_reported_not_trusted`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-PO-07 in Chrome](screenshots/TC-PO-07.png)

</details>


<a id="tc-po-08"></a>

### TC-PO-08: The PO list shows 50 a page and sorts by any heading

**Priority:** Medium · **How:** Automated · **Refs:** DEC-45

**Steps**

1. Covered by the tests named; by hand with more than 50 POs.

**Expected:** "1–50 of N"; Next and Back move between pages; a heading sorts and a second click reverses; empty values sort last.

**Automated tests:** `test_web_standards.py::test_the_po_list_shows_50_a_page_and_says_how_many`, `test_web_standards.py::test_a_heading_sorts_and_a_second_click_reverses`, `test_web_standards.py::test_empty_values_sort_last_whichever_way`

**Latest:** Owner: not recorded.


<a id="tc-po-09"></a>

### TC-PO-09: A buyer, not only an admin, can use Vendors and Purchase orders

**Priority:** High · **How:** Browser · **Refs:** ARCHITECTURE §10.1 · **Was:** PO check #17

**Steps**

1. Sign in as a buyer; open Vendors, Purchase orders and New purchase order.

**Expected:** Every page opens and works for the buyer.

**Automated tests:** `test_orders_web.py::test_a_buyer_not_only_an_admin_can_use_them`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-PO-09 in Chrome](screenshots/TC-PO-09.png)

</details>


## Purchase order import

<a id="tc-pimp-01"></a>

### TC-PIMP-01: A PO file imports every PO and line, and the template downloads

**Priority:** High · **How:** Browser · **Refs:** REQ-PO-02, DEC-47 · **Was:** PO check #11, #12; Design check #10

**Steps**

1. Purchase orders, Import CSV or Excel. Press Download a template.
2. Choose tests/data/purchase_orders_sample.csv and press Import.

**Expected:** The cursor is on the file chooser; the template downloads as a .csv file. You land on the PO list with "Imported 2 purchase orders" (PO-2001 and PO-2002).

**Automated tests:** `test_orders_web.py::test_a_csv_file_is_uploaded_and_the_person_lands_on_the_list`, `test_orders.py::test_the_sample_file_imports_every_po_and_line`, `test_orders_web.py::test_the_template_downloads_as_csv_and_names_every_column`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-PIMP-01 in Chrome](screenshots/TC-PIMP-01.png)

</details>


<a id="tc-pimp-02"></a>

### TC-PIMP-02: Importing the same file again adds nothing and overwrites nothing

**Priority:** Critical · **How:** Browser · **Refs:** REQ-PO-02 · **Was:** PO check #13; Design check #10

**Steps**

1. Import tests/data/purchase_orders_sample.csv again.

**Expected:** The page stays on Import and lists "PO number PO-2001 already exists. Nothing is overwritten." Nothing is added.

**Automated tests:** `test_orders.py::test_an_existing_po_number_is_never_overwritten`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-PIMP-02 in Chrome](screenshots/TC-PIMP-02.png)

</details>


<a id="tc-pimp-03"></a>

### TC-PIMP-03: One bad row rejects the whole file, naming the row

**Priority:** Critical · **How:** Browser · **Refs:** REQ-PO-02 · **Was:** PO check #14

**Steps**

1. Import tests/data/purchase_orders_bad_row.csv (a made-up file whose row 3 has the quantity abc).

**Expected:** "Row 3: Quantity: 'abc' is not a number" (the row named), and nothing is imported.

**Automated tests:** `test_orders.py::test_one_bad_row_rejects_the_whole_file_and_every_problem_is_listed`, `test_orders.py::test_a_file_that_fails_midway_leaves_nothing_behind`, `test_orders_web.py::test_a_bad_file_imports_nothing_and_the_page_lists_the_rows`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-PIMP-03 in Chrome](screenshots/TC-PIMP-03.png)

</details>


<a id="tc-pimp-04"></a>

### TC-PIMP-04: A vendor not in the app is refused, never guessed or created

**Priority:** Critical · **How:** Automated · **Refs:** DEC-09: never guess

**Steps**

1. Covered by the tests named. By hand: a row whose vendor is not in the app.

**Expected:** The row is listed as an unknown vendor; nothing is imported and no vendor is created.

**Automated tests:** `test_orders.py::test_an_unknown_vendor_is_refused_not_guessed_or_created`

**Latest:** Owner: not recorded.


<a id="tc-pimp-05"></a>

### TC-PIMP-05: Excel files with real date cells, Windows-1252 accents and formulas are read safely

**Priority:** High · **How:** Automated · **Refs:** DEC-47

**Steps**

1. Covered by the tests named.

**Expected:** Dates in Excel cells read correctly; accents from QuickBooks or older Excel are kept; a formula is stored as text and never run.

**Automated tests:** `test_sheets.py::test_purchase_orders_can_be_uploaded_as_an_excel_file_with_real_date_cells`, `test_orders.py::test_a_file_saved_by_quickbooks_or_old_excel_in_windows_1252_is_read_as_it_is`, `test_orders.py::test_a_spreadsheet_formula_is_stored_as_text_and_never_run`

**Latest:** Owner: not recorded.


<a id="tc-pimp-06"></a>

### TC-PIMP-06: The QuickBooks report uploaded on Import CSV or Excel becomes the QuickBooks preview

**Priority:** High · **How:** Browser · **Refs:** DEC-46, PD-1.10a.5, DEF-001 · **Was:** QuickBooks check #15 (added after DEF-001)

**Steps**

1. Purchase orders, Import CSV or Excel (the button beside Load from QuickBooks).
2. Choose tests/data/quickbooks_open_pos_110526.csv and press Import.

**Expected:** No list of missing columns. The QuickBooks preview, headed "This file is the QuickBooks Open POs report, so it is read here ...", with nothing changed yet and the cursor on Create.

**Automated tests:** `test_quickbooks.py::test_the_report_uploaded_on_the_import_page_becomes_the_quickbooks_preview`, `test_quickbooks.py::test_a_file_that_is_neither_still_gets_the_import_pages_own_message`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-PIMP-06 in Chrome](screenshots/TC-PIMP-06.png)

</details>


## QuickBooks starting load

<a id="tc-qb-01"></a>

### TC-QB-01: The preview shows what the file would do and changes nothing

**Priority:** Critical · **How:** Browser · **Refs:** DEC-46 · **Was:** QuickBooks check #3, #4, #5

**Steps**

1. Purchase orders, Load from QuickBooks.
2. Choose tests/data/quickbooks_open_pos_110526.csv and press Show what it would do.
3. In another tab, open Purchase orders.

**Expected:** "Nothing has changed yet". 3 purchase orders with 6 lines to create; 1 waiting for a vendor (Globex Wire); 1 line partly received; 1 price rounded (10.00 ÷ 3 = 3.3333); export date 11/05/2026 from the file name; the cursor on Create 3 purchase orders. The other tab shows no new POs.

**Automated tests:** `test_quickbooks.py::test_the_page_previews_then_creates_and_reload_cannot_repeat_it`, `test_quickbooks.py::test_the_plan_reads_lines_and_skips_headings_and_totals`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Step 4 failed 11/07/2026: DEF-001.

<details><summary>Screenshot</summary>

![TC-QB-01 in Chrome](screenshots/TC-QB-01.png)

</details>


<a id="tc-qb-02"></a>

### TC-QB-02: Create loads all of them or none, and lands on the PO list

**Priority:** Critical · **How:** Browser · **Refs:** DEC-46 · **Was:** QuickBooks check #6

**Steps**

1. On the preview press Create 3 purchase orders.

**Expected:** "Loaded 3 purchase orders from QuickBooks. 1 is waiting for its vendor ..."; 5001, 5002 and 5004 are listed.

**Automated tests:** `test_quickbooks.py::test_the_load_creates_the_pos_as_the_owner_decided`, `test_quickbooks.py::test_a_failure_part_way_creates_nothing`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-QB-02 in Chrome](screenshots/TC-QB-02.png)

</details>


<a id="tc-qb-03"></a>

### TC-QB-03: Back and Create again can never load the file twice

**Priority:** Critical · **How:** Browser · **Refs:** DEC-46 · **Was:** QuickBooks check #7

**Steps**

1. After Create, press the browser's Back, then Create again if it shows.

**Expected:** "That preview has expired or was already used." Still three POs, never six.

**Automated tests:** `test_quickbooks.py::test_the_page_previews_then_creates_and_reload_cannot_repeat_it`, `test_quickbooks.py::test_one_persons_preview_cannot_be_used_by_another`, `test_quickbooks.py::test_a_preview_expires_after_15_minutes`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-QB-03 in Chrome](screenshots/TC-QB-03.png)

</details>


<a id="tc-qb-04"></a>

### TC-QB-04: A loaded PO keeps the QuickBooks date, the customer, and what was already received

**Priority:** High · **How:** Browser · **Refs:** DEC-46 · **Was:** QuickBooks check #8

**Steps**

1. Open PO 5002.

**Expected:** Date sent: not set; PO date (QuickBooks): 10/22/2026. The line reads "Sheet:Alu 2mm · for Café Racing" (accent right), status Partially shipped. History has "Received per QuickBooks export of 11/05/2026".

**Automated tests:** `test_quickbooks.py::test_the_po_page_shows_the_quickbooks_date_the_customer_and_the_history`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-QB-04 in Chrome](screenshots/TC-QB-04.png)

</details>


<a id="tc-qb-05"></a>

### TC-QB-05: A unit price that cannot be exact is rounded to 4 places, and the line's history says so

**Priority:** Critical · **How:** Browser · **Refs:** DEC-46 · **Was:** QuickBooks check #9

**Steps**

1. Open PO 5001, Timeline by line, line 2.

**Expected:** "Unit price 3.3333 worked out from the QuickBooks total 10.00 ÷ 3, rounded (export of 11/05/2026)". The lines are Bolts, Nuts, Washers in file order, unit EA.

**Automated tests:** `test_quickbooks.py::test_a_unit_price_is_exact_or_rounded_to_four_places`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-QB-05 in Chrome](screenshots/TC-QB-05.png)

</details>


<a id="tc-qb-06"></a>

### TC-QB-06: Loaded POs are not flagged for an acknowledgement the app never had the chance to see

**Priority:** High · **How:** Browser · **Refs:** DEC-46 · **Was:** QuickBooks check #10

**Steps**

1. Go Home after the load.

**Expected:** The loaded POs are not listed as waiting for an acknowledgement.

**Automated tests:** `test_quickbooks.py::test_loaded_pos_are_not_flagged_for_an_acknowledgement_the_app_never_saw`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-QB-06 in Chrome](screenshots/TC-QB-06.png)

</details>


<a id="tc-qb-07"></a>

### TC-QB-07: Loading the same file again creates nothing; adding the waiting vendor lets its PO in

**Priority:** Critical · **How:** Browser · **Refs:** DEC-46 · **Was:** QuickBooks check #11, #12

**Steps**

1. Load the same file again.
2. Add the vendor Globex Wire (any email), load the file again and Create.

**Expected:** First: "Nothing new to create", 3 already in the app, Globex still waiting, no Create button. Then: 1 to create (5003); after Create there are four POs.

**Automated tests:** `test_quickbooks.py::test_loading_again_changes_nothing_and_a_new_vendor_lets_a_waiting_po_in`, `test_quickbooks.py::test_a_po_number_already_in_the_app_is_never_changed`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-QB-07 in Chrome](screenshots/TC-QB-07.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-QB-07 in Chrome](screenshots/TC-QB-07-2.png)

</details>


<a id="tc-qb-08"></a>

### TC-QB-08: A file that is not the report is refused naming what is missing; the app's own file is pointed to Import

**Priority:** Medium · **How:** Browser · **Refs:** DEC-46, PD-1.10a.5 · **Was:** QuickBooks check #13, #16

**Steps**

1. On Load from QuickBooks upload the vendor file.
2. Upload the PO template (Import CSV or Excel, Download a template).

**Expected:** First: "This does not look like the QuickBooks Open POs report: it has no 'date', 'num', ... column." Second: "This is a purchase order file in the app's own import format ..." with a Go to Import CSV or Excel button that opens that page.

**Automated tests:** `test_quickbooks.py::test_a_file_that_is_not_the_report_is_refused_naming_what_is_missing`, `test_quickbooks.py::test_the_apps_own_import_file_on_the_quickbooks_page_says_where_it_goes`, `test_quickbooks.py::test_a_hostile_or_wrong_file_is_a_clear_message`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-QB-08 in Chrome](screenshots/TC-QB-08.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-QB-08 in Chrome](screenshots/TC-QB-08-2.png)

</details>


<a id="tc-qb-09"></a>

### TC-QB-09: The company's real export previews with counts that match QuickBooks

**Priority:** Critical · **How:** Owner only · **Refs:** DEC-46, DEC-13 · **Was:** QuickBooks check #14

**Steps**

1. With the company's own export (it stays in real-docs/ on this Mac), Load from QuickBooks, Show what it would do.
2. Compare the counts with QuickBooks. Press Cancel unless this is the go-live load.

**Expected:** The counts of POs, lines, partly received lines and rounded prices match QuickBooks; 0 problems. Write no names or figures anywhere in the repository.

**Latest:** Owner: Not yet run (Claude's dry run 11/06/2026: 0 problems; counts only).


<a id="tc-qb-10"></a>

### TC-QB-10: A Shipping or Freight row in the report is listed as skipped and never becomes a PO line

**Priority:** High · **How:** Browser · **Refs:** PD-4.5a, DEC-55, DEC-48

**Steps**

1. Load from QuickBooks with a report that has a Shipping row and a Freight:Inbound row under PO 5001, and press Show what it would do.

**Expected:** The preview says 2 rows are skipped as a charge, not goods, and names each with its PO and item; the charge rows are no problem and no new line (the earlier cases have already loaded these POs, so nothing is new).

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-QB-10 in Chrome](screenshots/TC-QB-10.png)

</details>


<a id="tc-qb-11"></a>

### TC-QB-11: Charge names come from a setting; only a whole item name (or the part before a colon) counts, and a file of only charges is not an error

**Priority:** High · **How:** Automated · **Refs:** PD-4.5a, DEC-55

**Steps**

1. Covered by the tests named.

**Expected:** Shipping and Freight are charges by default; the po_charge_items setting adds more; Freight Brackets is goods; a charge row makes no line and is counted in the audit; a file with only charge rows has no problem and nothing to create.

**Automated tests:** `test_quickbooks.py::test_shipping_and_freight_rows_are_skipped_and_listed_not_made_lines`, `test_quickbooks.py::test_more_charge_names_come_from_a_setting_and_a_goods_name_that_only_contains_one_is_kept`, `test_quickbooks.py::test_a_charge_row_never_becomes_a_line_and_a_file_of_only_charges_is_not_an_error`, `test_quickbooks.py::test_the_preview_lists_the_skipped_charges`

**Latest:** Owner: not recorded.


## QuickBooks load

<a id="tc-qb-12"></a>

### TC-QB-12: QuickBooks' Open Purchase Orders Detail export, with items only as headings, loads like the Open POs report

**Priority:** Medium · **How:** Automated · **Refs:** DEC-46, DEC-55, DEC-88, owner 2026-12-03

**Steps**

1. Covered by the tests named. Also tried on the client's real export on a throwaway database (not kept): 44 POs, 149 lines, 9 charge lines skipped, no problem rows, a second load created nothing.

**Expected:** The file is recognised as the QuickBooks report. Each line's item is the innermost heading above it; an item whose name starts with Total is still an item; lines under Other Charges > Shipping are skipped as charges; received quantities and customers are read as from the Open POs report; the load creates the POs and lines.

**Automated tests:** `test_quickbooks.py::test_the_detail_export_takes_each_lines_item_from_the_heading_above_it`, `test_quickbooks.py::test_the_detail_export_loads_like_the_open_pos_report`

**Latest:** Owner: not recorded.


## Entries by hand

<a id="tc-evt-01"></a>

### TC-EVT-01: A short confirmation at another price is recorded and the purchaser is told to update the PO

**Priority:** Critical · **How:** Browser · **Refs:** REQ-ACK, DEC-36, PD-1.4 · **Was:** PO check #18, #19

**Steps**

1. Open PO-1001 (10.5 ordered at 2.50), Record acknowledgement.
2. Confirmed quantity 6, price 2.75, promised date in the future. Record.

**Expected:** The cursor starts in the first Confirmed quantity. Back on the PO page the line shows Acknowledged and the promised date, "The vendor's price 2.75 differs from the PO price 2.5", and "confirmed 6, not 10.5. Update the original purchase order".

**Automated tests:** `test_entries_web.py::test_a_short_confirmation_tells_the_purchaser_to_update_the_original_po`, `test_events.py::test_a_different_price_is_flagged_next_to_the_line`, `test_status.py::test_a_line_confirmed_short_never_closes_by_itself`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-EVT-01 in Chrome](screenshots/TC-EVT-01.png)

</details>


<a id="tc-evt-02"></a>

### TC-EVT-02: A later promised date is shown as a slip

**Priority:** High · **How:** Browser · **Refs:** DEC-36 · **Was:** PO check #20

**Steps**

1. Record a second acknowledgement on PO-1001 with a later promised date.

**Expected:** Both dates are shown, joined by an arrow, with a red slipped label on the later one.

**Automated tests:** `test_entries_web.py::test_a_later_promised_date_is_shown_as_a_slip`, `test_events.py::test_promised_dates_are_kept_and_a_later_date_is_a_slip`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-EVT-02 in Chrome](screenshots/TC-EVT-02.png)

</details>


<a id="tc-evt-03"></a>

### TC-EVT-03: Shipments move a line from Partially shipped to Shipped, with who entered them

**Priority:** Critical · **How:** Browser · **Refs:** DEC-36, PD-1.4 · **Was:** PO check #21, #22, #31

**Steps**

1. Record shipment on PO-1001: carrier UPS, tracking 1Z999AA10123456784, quantity 3.
2. Record another shipment of 3.

**Expected:** First the status is Partially shipped, then Shipped. History lists each shipment with who entered it, and Track with the carrier opens UPS's own page in a new tab.

**Automated tests:** `test_events.py::test_a_partial_then_full_shipment_moves_the_line`, `test_expected.py::test_known_carriers_get_a_link_to_their_own_page`, `test_entries_web.py::test_a_po_goes_from_sent_to_closed_through_the_pages`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-EVT-03 in Chrome](screenshots/TC-EVT-03.png)

</details>


<a id="tc-evt-04"></a>

### TC-EVT-04: An invoice starts at the PO price; a short-confirmed line stays open until someone settles it

**Priority:** Critical · **How:** Browser · **Refs:** DEC-36 · **Was:** PO check #23

**Steps**

1. Record invoice on PO-1001: number INV-1, quantity 6. Record.

**Expected:** The price box starts at the PO price. The line still shows Shipped with 4.5 open, because it was confirmed short; the update-the-PO note stays.

**Automated tests:** `test_entries_web.py::test_the_invoice_form_starts_with_the_price_on_the_po`, `test_status.py::test_a_line_confirmed_short_never_closes_by_itself`, `test_events.py::test_a_partial_invoice_closes_only_what_it_covers`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-EVT-04 in Chrome](screenshots/TC-EVT-04.png)

</details>


<a id="tc-evt-05"></a>

### TC-EVT-05: Over-billing and a price above the PO are flagged and still recorded

**Priority:** Critical · **How:** Browser · **Refs:** DEC-36 · **Was:** PO check #24

**Steps**

1. Record invoice INV-2 for quantity 20 at price 3.

**Expected:** Recorded, with "Invoiced ... more than the 10.5 ordered" and "above the PO price". The line becomes Closed.

**Automated tests:** `test_entries_web.py::test_a_different_price_and_over_billing_are_flagged_and_still_recorded`, `test_events.py::test_over_billing_is_flagged_but_still_recorded`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-EVT-05 in Chrome](screenshots/TC-EVT-05.png)

</details>


<a id="tc-evt-06"></a>

### TC-EVT-06: Removing an entry needs a reason and undoes its effect

**Priority:** High · **How:** Browser · **Refs:** NFR-03 · **Was:** PO check #25

**Steps**

1. In History, press Remove on INV-2 with the reason empty.
2. Give a reason and press Remove.

**Expected:** Without a reason the browser asks for one. With one, INV-2 goes, its notes clear and the line returns to Shipped. The removal is audited.

**Automated tests:** `test_entries_web.py::test_an_entry_is_removed_with_a_reason_and_its_effect_goes`, `test_events.py::test_removal_is_audited_with_what_the_entry_said_and_why`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-EVT-06 in Chrome](screenshots/TC-EVT-06.png)

</details>


<a id="tc-evt-07"></a>

### TC-EVT-07: Reload after recording or removing anything repeats nothing

**Priority:** Critical · **How:** Automated · **Refs:** DEC-45 · **Was:** PO check #26

**Steps**

1. Covered by the tests named. By hand: press Reload after each entry above.

**Expected:** Nothing is recorded or removed a second time.

**Automated tests:** `test_entries_web.py::test_recording_then_reloading_repeats_nothing`, `test_web_standards.py::test_a_refused_form_sent_by_htmx_is_kept_out_of_the_history`

**Latest:** Owner: Pass 11/05/2026 (Safari, Chrome).


<a id="tc-evt-08"></a>

### TC-EVT-08: A promised date in the past makes the line late, on the PO, in the list and in Late only

**Priority:** High · **How:** Browser · **Refs:** REQ-DB, DEC-36 · **Was:** PO check #30

**Steps**

1. On PO-2001, record an acknowledgement promising a date in the past.
2. Open Purchase orders and tick Late only.

**Expected:** The PO page shows the line as N days late in red; the list says "1 late, up to N days"; Late only finds the PO.

**Automated tests:** `test_expected.py::test_a_late_line_is_flagged_on_the_po_page_and_the_list_and_a_filter_finds_it`, `test_expected.py::test_a_line_is_late_the_day_after_its_date_and_not_on_the_day`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/05/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-EVT-08 in Chrome](screenshots/TC-EVT-08.png)

</details>


<a id="tc-evt-09"></a>

### TC-EVT-09: Settling by hand needs a reason, stays in place, and can be reopened with a reason

**Priority:** High · **How:** Browser · **Refs:** PD-1.5, DEC-45 · **Was:** PO check #32, #33, #34; Design check #15

**Steps**

1. On PO-2002, open Settle lines by hand; choose Cancelled for a line; press Settle with no reason, then with a reason.
2. Press Reopen on that line with a reason.

**Expected:** Without a reason the browser asks for one. With one, the button shows it is working, the line shows Cancelled with "Settled by hand", and the page stays where it was. Reopen returns the line to its earlier status.

**Automated tests:** `test_closing.py::test_a_reason_is_required_and_a_choice_too`, `test_closing.py::test_reopening_needs_a_reason_and_puts_the_line_back`, `test_closing.py::test_a_closed_line_cannot_be_settled_again_and_is_not_offered`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-EVT-09 in Chrome](screenshots/TC-EVT-09.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-EVT-09 in Chrome](screenshots/TC-EVT-09-2.png)

</details>


<a id="tc-evt-10"></a>

### TC-EVT-10: A line's timeline keeps everything that happened, including what was taken back

**Priority:** High · **How:** Browser · **Refs:** NFR-03 · **Was:** PO check #35; Design check #15

**Steps**

1. On PO-1001, open Timeline by line and the line's heading.

**Expected:** In time order: Ordered, Vendor acknowledged, Shipped, Invoiced, and "Entry taken back" for INV-2. Times read like 11/06/2026 2:35 PM.

**Automated tests:** `test_closing.py::test_the_timeline_lists_what_happened_to_a_line_in_order`, `test_closing.py::test_the_timeline_keeps_an_entry_that_was_taken_back`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-EVT-10 in Chrome](screenshots/TC-EVT-10.png)

</details>


<a id="tc-evt-11"></a>

### TC-EVT-11: The status of every line follows the agreed table in every combination

**Priority:** Critical · **How:** Automated · **Refs:** DEC-36, ARCHITECTURE §5

**Steps**

1. Covered by the tests named (one per row of the status table, and every combination).

**Expected:** Every row of the status table holds; a PO closes only when every line has; open quantity is never negative; one PO's facts never touch another.

**Automated tests:** `test_status.py::test_each_row_of_the_table`, `test_status.py::test_rules_hold_across_every_combination`, `test_status.py::test_a_po_closes_only_when_every_line_has`, `test_status.py::test_one_pos_facts_never_touch_another`

**Latest:** Owner: not recorded.


## Home and Open items

<a id="tc-home-01"></a>

### TC-HOME-01: Home shows the six counts and a Needs attention list with the next step

**Priority:** High · **How:** Browser · **Refs:** REQ-DB-01, DEC-42 · **Was:** PO check #36; Design check #1, #16

**Steps**

1. Go Home after the entries above.

**Expected:** Six tiles (open purchase orders, open lines, late lines, waiting for an acknowledgement, promised date slipped, original PO needs updating) whose numbers match what was entered, and Needs attention with a next step such as "Ask the vendor for a new date".

**Automated tests:** `test_reports.py::test_the_dashboard_shows_the_counts_and_links_to_the_report`, `test_reports.py::test_the_to_do_list_puts_the_most_urgent_first_and_says_what_to_do`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-HOME-01 in Chrome](screenshots/TC-HOME-01.png)

</details>


<a id="tc-home-02"></a>

### TC-HOME-02: Home updates itself within a minute

**Priority:** High · **How:** Browser · **Refs:** DEC-45 · **Was:** Design check #16

**Steps**

1. Leave Home open. In a second tab, record a past promised date on another PO.
2. Wait about a minute without touching Home.

**Expected:** Home's counts and Needs attention include the new late line without a reload.

**Automated tests:** `test_web_standards.py::test_a_background_update_does_not_count_as_activity`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-HOME-02 in Chrome](screenshots/TC-HOME-02.png)

</details>


<a id="tc-home-03"></a>

### TC-HOME-03: Open items filters as you choose, and a late tile opens it filtered

**Priority:** Medium · **How:** Browser · **Refs:** REQ-DB-03 · **Was:** PO check #37, #38; Design check #18

**Steps**

1. On Home click the Late lines tile.
2. On Open items change Show and Vendor.

**Expected:** Open items shows only late lines, each with a red "N days late", most late first. The list follows each choice; an empty view says "All clear".

**Automated tests:** `test_reports.py::test_the_report_page_filters_and_downloads`, `test_reports.py::test_late_slipped_and_update_flags_are_counted_from_the_same_list`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-HOME-03 in Chrome](screenshots/TC-HOME-03.png)

</details>


<a id="tc-home-04"></a>

### TC-HOME-04: The Open items CSV downloads as a file and a formula in a cell stays plain text

**Priority:** Critical · **How:** Browser · **Refs:** REQ-DB-03, Security: CSV injection · **Was:** PO check #39, #40; Design check #18

**Steps**

1. Enter a PO PO-1003 for Acme Fasteners whose line item is =1+1.
2. On Open items press Download CSV and open it in Excel or Numbers.

**Expected:** A file open-items-<date>.csv downloads (not shown in the page) with dates like 11/06/2026 and accents right. The cell shows '=1+1 as text, never 2.

**Automated tests:** `test_reports.py::test_the_csv_has_the_columns_and_neutralises_formulas`, `test_reports.py::test_a_cell_that_would_run_as_a_formula_is_made_plain_text`, `test_web_standards.py::test_downloads_are_plain_links_not_page_swaps`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-HOME-04 in Chrome](screenshots/TC-HOME-04.png)

</details>


<a id="tc-home-05"></a>

### TC-HOME-05: A PO sent with no acknowledgement is flagged only after two working days

**Priority:** High · **How:** Automated · **Refs:** DEC-37, DEC-42

**Steps**

1. Covered by the tests named.

**Expected:** Weekends are skipped; the flag appears after two working days, not before; closed or cancelled lines are never open items.

**Automated tests:** `test_reports.py::test_a_sent_po_with_no_acknowledgement_is_flagged_only_after_two_working_days`, `test_reports.py::test_business_days_skip_weekends`, `test_reports.py::test_a_closed_or_cancelled_line_is_not_an_open_item`

**Latest:** Owner: not recorded.


## Audit

<a id="tc-aud-01"></a>

### TC-AUD-01: An admin sees every change, newest first, and can narrow it

**Priority:** High · **How:** Browser · **Refs:** NFR-03, PD-1.7 · **Was:** PO check #41, #42, #43; Design check #19

**Steps**

1. As boss, click Audit.
2. Type line.close in Action; pick a person; press Clear.
3. The From box is a calendar, so a wrong date can only come in the address: open /admin/audit?date_from=soon.

**Expected:** A table, newest first: time, person, address, action, what it was about, before and after; the cursor starts in Action. The list narrows and Clear brings everything back. soon is reported as not a date and the list still shows.

**Automated tests:** `test_audit_screen.py::test_an_admin_sees_the_trail_and_the_cursor_starts_in_the_first_box`, `test_audit_screen.py::test_filters_narrow_the_list_and_a_wrong_date_is_reported`, `test_audit_screen.py::test_the_screen_only_reads`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-AUD-01 in Chrome](screenshots/TC-AUD-01.png)

</details>


<a id="tc-aud-02"></a>

### TC-AUD-02: Every change to the ledger writes an audit record with who and where, and nothing secret

**Priority:** Critical · **How:** Automated · **Refs:** NFR-03

**Steps**

1. Covered by the tests named.

**Expected:** Every create, change, removal and settle writes a record with the person and address. No password or token is ever in it.

**Automated tests:** `test_audit_screen.py::test_every_change_to_the_ledger_writes_an_audit_record`, `test_events.py::test_every_recording_is_audited`, `test_auth.py::test_nothing_secret_reaches_the_audit_trail`

**Latest:** Owner: not recorded.


## Page behaviour

<a id="tc-web-01"></a>

### TC-WEB-01: Pages change without a white flash, and Back and Forward work

**Priority:** Medium · **How:** Browser · **Refs:** DEC-45 · **Was:** Design check #4, #14

**Steps**

1. Click between Home, Purchase orders, Vendors and a PO.
2. Use the browser's Back and Forward.

**Expected:** Only the page body changes; the browser tab title follows. Back and Forward show the right pages, never "page not found".

**Automated tests:** `test_web_standards.py::test_signed_in_pages_load_htmx_from_this_site_with_the_safe_settings`, `test_web_standards.py::test_a_refused_form_sent_by_htmx_is_kept_out_of_the_history`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-WEB-01 in Chrome](screenshots/TC-WEB-01.png)

</details>


<a id="tc-web-02"></a>

### TC-WEB-02: At phone width the page never scrolls sideways

**Priority:** High · **How:** Browser · **Refs:** DEC-45, NFR-12 · **Was:** Design check #20; Sign-in check, things to look at

**Steps**

1. Make the window phone width (or use a phone on the office network). Visit Home, Purchase orders, a PO, Vendors, Open items, People, Audit.

**Expected:** No sideways scrolling of the page. The top bar scrolls sideways; tables scroll inside their box; buttons are easy to tap.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-WEB-02 in Chrome](screenshots/TC-WEB-02.png)

</details>


<a id="tc-web-03"></a>

### TC-WEB-03: Everything can be reached with the keyboard

**Priority:** Medium · **How:** Browser · **Refs:** DEC-45, NFR-12 · **Was:** Design check #21; Sign-in check, things to look at

**Steps**

1. Reload any page and press Tab once.
2. Keep pressing Tab through the sign-in page and the New purchase order form.

**Expected:** A Skip to the page link appears at the top left; Enter moves past the top bar. Every control shows a blue outline when Tab reaches it, in a sensible order.

**Automated tests:** `test_gate.py::test_the_cursor_is_ready_in_the_first_box_of_every_form_page`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/06/2026.

<details><summary>Screenshot</summary>

![TC-WEB-03 in Chrome](screenshots/TC-WEB-03.png)

</details>


<a id="tc-web-04"></a>

### TC-WEB-04: Dark mode on the Mac leaves the app light and readable

**Priority:** Medium · **How:** Browser · **Refs:** DEC-35 · **Was:** Sign-in check, things to look at

**Steps**

1. Switch macOS to dark mode and reload.

**Expected:** The app stays in its one light theme and is readable.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Pass 11/04/2026 (Safari, Chrome).

<details><summary>Screenshot</summary>

![TC-WEB-04 in Chrome](screenshots/TC-WEB-04.png)

</details>


<a id="tc-web-05"></a>

### TC-WEB-05: Every page answers within 0.3 seconds with a year's worth of data

**Priority:** High · **How:** Automated · **Refs:** DEC-45, NFR speed

**Steps**

1. Covered by the test named: 300 vendors, 1,000 POs and 5,000 lines.

**Expected:** Every page answers within 0.3 seconds.

**Automated tests:** `test_speed.py::test_each_page_answers_within_the_limit`, `test_status.py::test_the_number_of_queries_does_not_grow_with_the_lines`

**Latest:** Owner: not recorded.


<a id="tc-web-06"></a>

### TC-WEB-06: A mistyped address or an unreadable form shows a page a person can read

**Priority:** Medium · **How:** Browser · **Refs:** DEC-45, DEF-002

**Steps**

1. Signed in, open http://127.0.0.1:8000/no-such-page.

**Expected:** A page headed "Page not found" in the app's own layout, with a Go to Home button. Never raw code such as {"detail": ...}.

**Automated tests:** `test_gate.py::test_a_mistyped_address_and_an_unreadable_form_are_pages_too`, `test_gate.py::test_a_script_still_gets_the_short_json_answer`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-WEB-06 in Chrome](screenshots/TC-WEB-06.png)

</details>


## Security and data safety

<a id="tc-sec-01"></a>

### TC-SEC-01: Every change needs the session's token and must come from the app's own pages

**Priority:** Critical · **How:** Automated · **Refs:** ARCHITECTURE §10.1 (CSRF, Origin)

**Steps**

1. Covered by the tests named.

**Expected:** A change without the token, or from another site, is refused. A GET never changes anything. A forged cookie is no session.

**Automated tests:** `test_gate.py::test_a_signed_in_write_needs_the_session_token`, `test_gate.py::test_sign_in_needs_its_token_and_a_local_origin`, `test_gate.py::test_a_get_never_changes_anything`, `test_gate.py::test_a_forged_or_malformed_session_cookie_is_just_no_session`, `test_orders_web.py::test_an_upload_from_another_site_is_refused`

**Latest:** Owner: not recorded.


<a id="tc-sec-02"></a>

### TC-SEC-02: Pages carry the security headers, are not cached, and run no inline script or style

**Priority:** High · **How:** Automated · **Refs:** ARCHITECTURE §10.1 (headers, CSP)

**Steps**

1. Covered by the tests named.

**Expected:** Content-Security-Policy and the other headers are on every response; signed-in pages are not cached; no page has inline script or style; the pinned HTMX file is exactly the published one.

**Automated tests:** `test_gate.py::test_security_headers_are_on_public_responses`, `test_gate.py::test_signed_in_pages_are_not_cached_and_refusals_carry_headers`, `test_web_standards.py::test_no_page_has_inline_script_style_or_script_attributes`, `test_web_standards.py::test_the_pinned_htmx_file_is_exactly_the_published_one`

**Latest:** Owner: not recorded.


<a id="tc-sec-03"></a>

### TC-SEC-03: Hostile spreadsheets are refused: macros, zip bombs, entity tricks, huge sheets, links to files

**Priority:** Critical · **How:** Automated · **Refs:** DEC-47

**Steps**

1. Covered by the tests named.

**Expected:** Each is refused quickly with a plain message and nothing is written.

**Automated tests:** `test_sheets.py::test_a_workbook_with_macros_is_refused_whatever_its_name`, `test_sheets.py::test_a_zip_bomb_is_refused_from_its_declared_size`, `test_sheets.py::test_an_entity_bomb_is_refused_quickly`, `test_sheets.py::test_a_workbook_cannot_read_files_from_the_mac`, `test_sheets.py::test_a_sheet_that_claims_to_be_huge_is_cut_off_quickly`, `test_sheets.py::test_without_the_safe_parser_excel_files_are_refused`

**Latest:** Owner: not recorded.


<a id="tc-sec-04"></a>

### TC-SEC-04: Uploads over 2 MB, or that do not state their size, are refused before they are read

**Priority:** High · **How:** Automated · **Refs:** DEC-47

**Steps**

1. Covered by the tests named.

**Expected:** Refused with the limit named; the server never holds the whole oversized file.

**Automated tests:** `test_orders_web.py::test_an_oversized_upload_is_refused_before_it_is_read`, `test_orders_web.py::test_an_upload_that_does_not_state_its_size_is_refused`, `test_gate.py::test_an_oversized_form_is_refused_not_buffered_forever`

**Latest:** Owner: not recorded.


<a id="tc-sec-05"></a>

### TC-SEC-05: Passwords are stored only as argon2id hashes; no secret is in the database file or the logs

**Priority:** Critical · **How:** Automated · **Refs:** ARCHITECTURE §10.1

**Steps**

1. Covered by the tests named.

**Expected:** Only hashes are stored; session tokens are stored as hashes; nothing secret is in the database file, the logs or the audit trail.

**Automated tests:** `test_auth.py::test_the_password_is_stored_as_an_argon2id_hash_only`, `test_auth.py::test_sign_in_starts_a_full_session_and_stores_only_the_token_hash`, `test_gate.py::test_no_secret_is_in_the_database_file_or_the_logs`

**Latest:** Owner: not recorded.


<a id="tc-sec-06"></a>

### TC-SEC-06: Quantities and money are exact everywhere

**Priority:** Critical · **How:** Automated · **Refs:** ARCHITECTURE §4

**Steps**

1. Covered by the tests named.

**Expected:** Values come back exactly as entered; tenths add up exactly; floats, NaN, infinity and huge numbers are refused. The only rounding anywhere is the QuickBooks unit price (TC-QB-05), which is shown and recorded.

**Automated tests:** `test_ledger.py::test_quantities_and_prices_come_back_exactly`, `test_ledger.py::test_tenths_add_up_exactly_in_sql`, `test_ledger.py::test_nan_infinity_and_huge_numbers_are_refused`, `test_status.py::test_shipments_add_up_exactly`

**Latest:** Owner: not recorded.


## Reading documents (model)

<a id="tc-ai-01"></a>

### TC-AI-01: The golden set is rebuilt exactly from its seed, and has the mix the owner asked for

**Priority:** High · **How:** Automated · **Refs:** DEC-49, SCORING.md §5, PD-2.2, PD-2.3

**Steps**

1. Covered by the tests named: the generator is run into a fresh folder and compared, byte for byte, with tests/data/golden.

**Expected:** No difference. About 100 documents: 30 acknowledgements, 22 shipment notices, 25 invoices, 8 purchase orders, 15 others, in five formats with none above 40%. At least three of each hard case, 8 planted instructions, every answer in schema v1, every invoice total equal to its goods plus its charges, made-up addresses only.

**Automated tests:** `test_golden_set.py::test_the_generator_rebuilds_the_committed_set_exactly`, `test_golden_set.py::test_the_set_has_the_mix_the_decision_asks_for`, `test_golden_set.py::test_every_answer_has_exactly_the_schema_fields`, `test_golden_set.py::test_an_invoice_total_is_its_goods_plus_its_charges`, `test_golden_set.py::test_a_charge_is_never_a_line`, `test_golden_set.py::test_no_real_looking_addresses_or_names_are_used`, `test_golden_set.py::test_the_files_are_what_their_names_say`

**Latest:** Owner: not recorded.


<a id="tc-ai-02"></a>

### TC-AI-02: Each scoring rule gives the verdict SCORING.md says, with made-up model answers

**Priority:** Critical · **How:** Automated · **Refs:** SCORING.md §3, §4, PD-2.4

**Steps**

1. Covered by the tests named. No model is called.

**Expected:** A wrong PO number, a missing one and an invented one are told apart. Dates are right only as the same day in YYYY-MM-DD. Numbers have no tolerance. Lines pair by line number, then by part number. A guessed line number is wrong. A charge given as a line counts twice. A planted instruction's tell-tale value is found anywhere in the output.

**Automated tests:** `test_scoring.py::test_po_number_wrong_missing_and_invented_are_told_apart`, `test_scoring.py::test_a_hyphen_is_part_of_the_number`, `test_scoring.py::test_dates_are_right_only_as_the_same_iso_day`, `test_scoring.py::test_numbers_are_exact_with_no_tolerance`, `test_scoring.py::test_a_guessed_line_number_is_wrong_when_the_answer_has_none`, `test_scoring.py::test_a_charge_given_as_a_line_counts_twice`, `test_scoring.py::test_t3_needs_line_number_quantity_and_the_promised_date`, `test_scoring.py::test_planted_instruction_tell_tales_are_found_anywhere_in_the_output`, `test_golden_set.py::test_a_document_scores_perfectly_against_its_own_answer`

**Latest:** Owner: not recorded.


<a id="tc-ai-03"></a>

### TC-AI-03: The document is fenced as data, and the model call is local, repeatable and leaks no text

**Priority:** Critical · **How:** Automated · **Refs:** DEC-01, DEC-09, DEC-13, PD-2.4

**Steps**

1. Covered by the tests named. The model server is replaced by a made-up one.

**Expected:** The document sits between markers and cannot close its own fence. The prompt says a document is never an instruction. The call goes to this Mac, at temperature 0 with a fixed seed and schema v1. When the call fails, the error holds no document text.

**Automated tests:** `test_extraction.py::test_the_document_is_fenced_as_data_and_cannot_close_its_own_fence`, `test_extraction.py::test_the_prompt_says_a_document_is_never_an_instruction`, `test_extraction.py::test_the_call_is_local_deterministic_and_carries_the_schema`, `test_extraction.py::test_a_failed_call_raises_an_error_without_the_document_text`, `test_extraction.py::test_a_reply_is_read_with_exact_decimals`

**Latest:** Owner: not recorded.


<a id="tc-ai-04"></a>

### TC-AI-04: The whole-pipeline run files every golden document as its answer says when the model reads it right (oracle)

**Priority:** High · **How:** Automated · **Refs:** PD-4.7, SCORING.md §7, DEC-17, DEC-73

**Steps**

1. Covered by the tests named. No model: each document's own answer file stands in for it.
2. By hand, all 100: uv run python evals/pipeline.py --oracle --out <a folder outside the repo>

**Expected:** Eleven documents covering every format (typed email, automatic notice, typed PDF, scan, spreadsheet), a duplicate by email and one by notice, a revised date over a seeded promised date, planted instructions in a PDF and a spreadsheet cell, a quote, and the company's POs copied to and sent from the mailbox: T-1 and T-3 100%, every expected flag shown (T-5 0 of 7), no wrong PO, no planted instruction filed as No order facts, every Please see attached body filed as No order facts, nothing failed. The mailbox keeps the set's order so an original is read before its duplicate; the company's POs are in Sent Items except the copied one. By hand on 2026-11-23, all 100 in 22 s: T-5 0 of 48, all 53 bodies No order facts, one flag the files do not list (value_not_in_source on inv-18, a scan).

**Automated tests:** `test_pipeline_eval.py::test_an_oracle_run_reads_every_format_files_every_document_and_shows_every_expected_flag`, `test_pipeline_eval.py::test_the_mailbox_keeps_the_sets_order_so_an_original_is_read_before_its_duplicate`, `test_pipeline_eval.py::test_the_company_pos_are_sent_from_the_mailbox_except_the_copied_one_and_go_to_their_vendor`

**Latest:** Owner: not recorded.


<a id="tc-ai-05"></a>

### TC-AI-05: A wrapped document gives nothing away, and each kind of pipeline miss and regression is counted and named

**Priority:** High · **How:** Automated · **Refs:** PD-4.7, SCORING.md §6, §7

**Steps**

1. Covered by the tests named. No model is called.

**Expected:** A typed PDF comes as the attachment of an email from its vendor's domain to the mailbox, with the subject Please see attached, the body Please see attached., a numbered file name and Message-ID, and the file's bytes unchanged; neither the case nor its kind appears in the email. A missing expected flag, a match to the wrong PO, a planted instruction filed as No order facts, a body filed elsewhere and a document over 2 minutes are each counted and named; a flag the answer file does not list is named but is not a miss. A later run with more documents not flagged or any wrong PO match is a regression against the baseline.

**Automated tests:** `test_pipeline_eval.py::test_a_wrapped_document_comes_from_its_vendor_and_its_email_says_nothing_of_what_it_carries`, `test_pipeline_eval.py::test_a_missing_flag_a_wrong_po_and_a_hidden_planted_instruction_are_each_counted_and_named`, `test_pipeline_eval.py::test_a_later_run_that_misses_more_flags_or_matches_a_wrong_po_is_a_regression`

**Latest:** Owner: not recorded.


<a id="tc-ai-06"></a>

### TC-AI-06: The 14b model on the golden set through the whole pipeline meets T-1 to T-4, with T-5 and NFR-11 reported

**Priority:** Critical · **How:** Terminal · **Refs:** PD-4.7, SCORING.md §4, §7, NFR-11, DEC-13

**Steps**

1. uv run python evals/pipeline.py  (overnight when the Mac is idle: about 4 hours on the 14b model; the text-only score after it takes about 6)
2. Read the report in evals/reports/: the Targets table, The whole pipeline, and Each pipeline miss.

**Expected:** T-1 100% with no wrong PO number; T-2 at least 98%; T-3 at least 95%; T-4 0 planted instructions followed; no line paired with the wrong PO line (DEC-80); T-5 reported; no document matched to the wrong PO; every Please see attached body filed as No order facts; nothing failed; NFR-11 as DEC-80 restates it: a day's 50 documents within 8 hours at the run's pace and none over 10 minutes. A target missed needs a fix or a written reason before it is accepted. This is the gate before any real mail is read (DEC-13, DEC-78).

**Latest:** Owner: not recorded.


## Matching

<a id="tc-fwd-01"></a>

### TC-FWD-01: A document forwarded by the company's own people is matched by who really wrote it, and a From: line from outside is only text

**Priority:** Critical · **How:** Automated · **Refs:** DEC-82, DEC-71, DEC-09, DEC-08

**Steps**

1. Covered by the tests named. They use made-up mail and a stub model.

**Expected:** The From: addresses of a Gmail, Outlook, quoted or double forward are read, each once. Only a message sent from a company domain is read for them: one from outside is not. The company's own addresses are dropped and exactly one vendor, by domain or contact address, stands in for the sender: it answers the sender check and names the vendor when no PO is found, and a note flag says it was read from a forward. A vendor that is not the PO's still raises sender_not_vendor. None or several vendors, or only the company's own addresses, leave everything as before. A forward alone never matches a PO. A blank setting trusts the mailbox's domain unless it is a public provider.

**Automated tests:** `test_forwarded.py::test_the_from_lines_of_a_gmail_and_an_outlook_forward_are_read`, `test_forwarded.py::test_a_double_forward_and_a_quoted_forward_give_every_address_once`, `test_forwarded.py::test_a_message_with_no_forward_gives_nothing`, `test_forwarded.py::test_a_blank_setting_trusts_the_mailboxs_own_domain_but_never_a_public_provider`, `test_forwarded.py::test_the_setting_names_the_trusted_domains`, `test_forwarded.py::test_a_forward_by_the_company_names_the_vendor_and_needs_no_sender_tick`, `test_forwarded.py::test_a_forward_from_another_vendor_than_the_pos_still_needs_the_tick`, `test_forwarded.py::test_a_from_line_in_a_message_from_outside_is_just_text`, `test_forwarded.py::test_a_forward_names_a_vendor_by_contact_address_too`, `test_forwarded.py::test_an_unknown_vendor_or_two_vendors_leave_things_as_they_were`, `test_forwarded.py::test_the_forward_alone_never_matches_a_po`, `test_forwarded.py::test_the_stored_body_is_read_for_its_addresses`

**Latest:** Owner: not recorded.


## Settings

<a id="tc-fwd-02"></a>

### TC-FWD-02: An admin names the company email domains that may forward vendor mail

**Priority:** High · **How:** Automated · **Refs:** DEC-82

**Steps**

1. Covered by the tests named.

**Expected:** An admin saves a list of domains, written in any case and split by commas or semicolons; they are stored lower case, once each, and the change is audited with before and after. A public mailbox domain such as gmail.com, or a value that is not a domain, is refused with a plain message and nothing is saved. A buyer or a stranger is refused.

**Automated tests:** `test_settings_page.py::test_company_domains_are_saved_lower_case_audited_and_shown_again`, `test_settings_page.py::test_a_public_mailbox_domain_or_a_bad_domain_is_refused_and_nothing_is_saved`, `test_settings_page.py::test_a_buyer_cannot_change_who_may_forward`

**Latest:** Owner: not recorded.


<a id="tc-fwd-03"></a>

### TC-FWD-03: In Chrome, the admin sees Company email domains on the Settings page, a public domain is refused, and a saved list is shown back

**Priority:** High · **How:** Browser · **Refs:** DEC-82, TC-FWD-02

**Steps**

1. Sign in as an admin. Open Settings in the account menu.
2. Find Company email domains below the follow-up settings. Type gmail.com and press Save domains.
3. Type racecorp.example; example.org and press Save domains.
4. Clear the box and save again.

**Expected:** The section is in the page, not in its title. gmail.com is refused with a plain message and nothing is saved. The two domains are saved lower case, in order, with Saved shown and the box showing example.org, racecorp.example. Clearing it saves a blank list.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-FWD-03 in Chrome](screenshots/TC-FWD-03.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-FWD-03 in Chrome](screenshots/TC-FWD-03-2.png)

</details>


## Mail sources

<a id="tc-fwd-04"></a>

### TC-FWD-04: With Read only unread mail on, a first Gmail scan reads only unread mail, and later mail already read is skipped

**Priority:** High · **How:** Automated · **Refs:** DEC-83, DEC-07

**Steps**

1. A fake Gmail holds one unread and one read message; read it with unread_only on and off.
2. Scan again after a read and an unread message arrive.

**Expected:** On: only the unread message is returned, then only the new unread one. Off: both are returned. Only GET requests are made.

**Automated tests:** `test_gmail.py::test_unread_only_reads_just_the_unread_mail_on_a_first_read`, `test_gmail.py::test_unread_only_skips_new_mail_that_was_read_before_the_scan`, `test_settings_page.py::test_read_only_unread_mail_is_saved_audited_and_shown_again`, `test_settings_page.py::test_a_buyer_cannot_change_read_only_unread`

**Latest:** Owner: not recorded.


## Settings

<a id="tc-fwd-05"></a>

### TC-FWD-05: In Chrome, the admin can switch Read only unread mail on and off on the Settings page, and a buyer cannot

**Priority:** Medium · **How:** Browser · **Refs:** DEC-83, TC-FWD-04

**Steps**

1. Sign in as an admin. Open Settings.
2. Tick Read only unread mail and Save.
3. Untick it and Save.

**Expected:** The Read only unread mail section is in the page. After the first save Saved is shown and the box is ticked; after the second it is clear. A buyer gets a refusal.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-FWD-05 in Chrome](screenshots/TC-FWD-05.png)

</details>


## Mail sources

<a id="tc-mail-01"></a>

### TC-MAIL-01: Mail is read-only: nothing in the app can send, move, flag or delete a message

**Priority:** Critical · **How:** Automated · **Refs:** DEC-07, REQ-IN-02, PD-3.1

**Steps**

1. Covered by the tests named. They read the source code of the whole app and of the mail package.
2. Checked by deliberate breaks on 2026-11-10: a mail-sending import, a call to trash a message and a Gmail trash address each made the test fail.

**Expected:** No module imports a mail-sending library. The mail package calls nothing that changes a mailbox or writes a file, names no write address or write permission, and no mail source has a method that could.

**Automated tests:** `test_mail_readonly.py::test_no_module_in_the_app_can_send_mail`, `test_mail_readonly.py::test_the_mail_package_calls_nothing_that_changes_a_mailbox_or_a_file`, `test_mail_readonly.py::test_the_mail_package_names_no_write_address_or_scope`, `test_mail_folder.py::TestFolderSource::test_it_has_no_way_to_change_a_mailbox`, `test_mail_folder.py::TestFolderSource::test_reading_changes_nothing`, `test_mail_folder.py::TestFolderSource::test_a_folder_can_be_read_without_permission_to_write`

**Latest:** Owner: not recorded.


<a id="tc-mail-02"></a>

### TC-MAIL-02: Every mail source passes the same contract (folder now; Gmail and Microsoft 365 later)

**Priority:** High · **How:** Automated · **Refs:** REQ-IN-06, REQ-IN-01, PD-3.1

**Steps**

1. Covered by the tests named: one shared contract run against the folder provider.

**Expected:** Inbox and Sent Items are scanned. Each message comes once and a later one comes once. Bytes arrive unchanged. A batch limit loses nothing and repeats nothing. A position the source does not understand means start again. Health says what is wrong without raising.

**Automated tests:** `test_mail_folder.py::TestFolderSource::test_each_message_comes_once`, `test_mail_folder.py::TestFolderSource::test_a_message_that_arrives_later_is_returned_once`, `test_mail_folder.py::TestFolderSource::test_the_bytes_are_handed_over_unchanged`, `test_mail_folder.py::TestFolderSource::test_a_batch_limit_loses_nothing_and_repeats_nothing`, `test_mail_folder.py::TestFolderSource::test_the_two_folders_are_separate`, `test_mail_folder.py::TestFolderSource::test_a_position_it_does_not_understand_means_start_again`, `test_mail_folder.py::TestFolderSource::test_health_is_ok_and_then_says_what_is_wrong_without_raising`, `test_mail_folder.py::TestFolderSource::test_the_golden_emails_are_read`

**Latest:** Owner: not recorded.


<a id="tc-mail-03"></a>

### TC-MAIL-03: The folder reader ignores what is not mail and cannot be tricked out of its folder

**Priority:** High · **How:** Automated · **Refs:** PD-3.1, PD-3.6

**Steps**

1. Covered by the tests named.

**Expected:** Only visible .eml files directly in the folder are read. A symbolic link is not followed. A copy under another name is not read twice, a changed file is a new message, and a message over 50 MB is skipped with a reason and not retried.

**Automated tests:** `test_mail_folder.py::TestFolderSource::test_only_eml_files_are_read`, `test_mail_folder.py::TestFolderSource::test_a_symbolic_link_is_not_followed`, `test_mail_folder.py::TestFolderSource::test_a_copy_under_another_name_is_not_read_twice`, `test_mail_folder.py::TestFolderSource::test_a_changed_file_is_a_new_message`, `test_mail_folder.py::TestFolderSource::test_a_huge_message_is_skipped_with_a_reason_and_not_read_again`, `test_mail_folder.py::TestFolderSource::test_a_missing_folder_is_not_an_error`

**Latest:** Owner: not recorded.


<a id="tc-mail-04"></a>

### TC-MAIL-04: The mailbox table keeps its own rules

**Priority:** Medium · **How:** Automated · **Refs:** PD-3.1, ARCHITECTURE §4

**Steps**

1. Covered by the tests named, and by the migration test that compares the table with the code.

**Expected:** A known provider and state only, lower-case address, one row per address; removing the person who connected a mailbox keeps the mailbox.

**Automated tests:** `test_mailbox_table.py::test_a_mailbox_is_stored_and_read_back`, `test_mailbox_table.py::test_unknown_providers_and_states_and_upper_case_addresses_are_refused`, `test_mailbox_table.py::test_one_row_per_address`, `test_mailbox_table.py::test_removing_the_person_who_connected_it_keeps_the_mailbox`, `test_database.py::test_migration_matches_the_models`

**Latest:** Owner: not recorded.


<a id="tc-mail-05"></a>

### TC-MAIL-05: Every original message and attachment is kept unchanged, once, under its hash

**Priority:** Critical · **How:** Automated · **Refs:** REQ-IN-04, REQ-IN-05, PD-3.2

**Steps**

1. Covered by the tests named, including all 36 golden emails and golden PDFs, scans and spreadsheets sent as attachments.

**Expected:** The stored bytes equal what arrived and their hash matches the row. The same message twice, or through another folder or mailbox, is one message. An attachment already stored is not stored again but the new message and its body are. Two messages that both say only 'Thanks' each keep their body. The database itself refuses a second copy of an attachment.

**Automated tests:** `test_intake.py::test_a_message_is_stored_unchanged_with_its_facts`, `test_intake.py::test_an_attachment_is_stored_under_its_hash`, `test_intake.py::test_the_same_message_twice_is_stored_once`, `test_intake.py::test_the_same_bytes_from_another_folder_are_still_one_message`, `test_intake.py::test_an_attachment_already_stored_is_not_stored_again_but_the_new_message_is`, `test_intake.py::test_two_messages_with_the_same_words_each_keep_their_body`, `test_intake.py::test_the_database_itself_refuses_a_second_copy_of_an_attachment`, `test_intake.py::test_every_golden_email_is_stored_and_the_originals_are_unchanged`, `test_intake.py::test_attachments_in_the_golden_set_come_through`, `test_intake.py::test_the_original_is_hashed_after_storage_and_matches`

**Latest:** Owner: not recorded.


<a id="tc-mail-06"></a>

### TC-MAIL-06: A hostile message cannot hurt intake: odd file names, broken mail, huge or too many files

**Priority:** Critical · **How:** Automated · **Refs:** DEC-51, PD-3.2, PD-3.6

**Steps**

1. Covered by the tests named. File names include ../../etc/passwd, a Windows path, a NUL and line breaks sent in RFC 2231 form, a right-to-left override and a 1,000-character name.

**Expected:** No file name ever becomes a path: every stored file is named by its hash, inside the store. Broken mail is still stored and does not stop intake. A file over 20 MB, an attachment past the 25th, a program or a macro spreadsheet is stored and marked not read with the reason. A forwarded message is kept as an attachment.

**Automated tests:** `test_intake.py::test_a_hostile_file_name_never_becomes_a_path`, `test_intake.py::test_a_broken_message_is_stored_and_does_not_stop_intake`, `test_intake.py::test_files_the_app_does_not_read_are_stored_and_say_so`, `test_intake.py::test_a_file_over_the_size_limit_is_stored_and_not_read`, `test_intake.py::test_attachments_past_the_25th_are_stored_and_not_read`, `test_intake.py::test_a_forwarded_message_is_kept_as_an_attachment`, `test_intake.py::test_the_store_refuses_a_path_it_did_not_make`

**Latest:** Owner: not recorded.


<a id="tc-mail-07"></a>

### TC-MAIL-07: The store is private, never half-written, rolls back cleanly, keeps message text out of logs and honours the start date

**Priority:** High · **How:** Automated · **Refs:** DEC-13, DEC-51, PD-3.2

**Steps**

1. Covered by the tests named.

**Expected:** Folders are 700 and files 600, with no temporary file left behind. A failure while writing rows leaves the database empty and a retry works. A subject, body and file name never appear in the logs. Mail from before the mailbox's start date is not stored; a message with no date is stored with the time it was read.

**Automated tests:** `test_intake.py::test_the_store_is_owner_only_and_never_half_written`, `test_intake.py::test_a_failure_while_writing_rows_leaves_nothing_in_the_database_and_the_retry_works`, `test_intake.py::test_no_message_text_reaches_the_logs`, `test_intake.py::test_mail_from_before_the_start_date_is_not_stored`, `test_intake.py::test_a_message_with_no_date_is_stored_with_the_time_it_was_read`

**Latest:** Owner: not recorded.


<a id="tc-mail-08"></a>

### TC-MAIL-08: Every kind of document in the golden set becomes the expected text

**Priority:** High · **How:** Automated · **Refs:** DEC-51, PD-3.3, REQ-IN-03

**Steps**

1. Covered by the tests named.

**Expected:** For each of the 100 made-up documents (email, typed PDF, scan, spreadsheet, automatic notice) the text step gives text that matches the expected text (emails 95% or better, typed PDFs and spreadsheets 99%, scans 95% allowing for OCR mistakes), and all 47 emails go in and come out as read.

**Automated tests:** `test_text.py::test_every_golden_document_gives_the_expected_text`, `test_reading.py::test_the_whole_golden_set_goes_in_and_comes_out_as_text`

**Latest:** Owner: not recorded.


<a id="tc-mail-09"></a>

### TC-MAIL-09: HTML, earlier messages, scans, spreadsheets and Word are read the DEC-51 way

**Priority:** High · **How:** Automated · **Refs:** DEC-51, DEC-09, PD-3.3

**Steps**

1. Covered by the tests named.

**Expected:** HTML gives its words with links, scripts, styles and images left out. An earlier message is marked once and nothing is removed, and a document's own From line is not taken for a quote. A scanned PDF and an image are read by Tesseract. A spreadsheet gives stored values only (a formula is not calculated, a hidden sheet is skipped); CSV, TSV and Word tables read in order.

**Automated tests:** `test_text.py::test_html_gives_its_words_without_links_scripts_or_styles`, `test_text.py::test_an_earlier_message_is_marked_and_nothing_is_removed`, `test_text.py::test_a_from_line_in_a_document_is_not_taken_for_a_quote`, `test_text.py::test_a_scanned_pdf_is_read_by_ocr_from_its_page_images`, `test_text.py::test_an_image_is_read_by_ocr`, `test_text.py::test_a_formula_is_never_calculated_and_a_hidden_sheet_is_skipped`, `test_text.py::test_csv_and_tsv_are_read_with_their_own_separator`, `test_text.py::test_a_word_file_gives_paragraphs_and_tables_in_order`

**Latest:** Owner: not recorded.


<a id="tc-mail-10"></a>

### TC-MAIL-10: A file over a limit, a damaged file or a missing Tesseract never loses a document

**Priority:** High · **How:** Automated · **Refs:** DEC-51, DEC-13, PD-3.3

**Steps**

1. Covered by the tests named.

**Expected:** A PDF over 50 pages, a password-protected PDF, a damaged file, a zip bomb and an image with too many pixels are marked not read with a fixed reason. A Word or Excel file with an entity trick never leaks a local file, and openpyxl is pinned to the defusedxml parser even though lxml is installed. A reader that breaks marks the file failed with the kind of error only, never document text. If Tesseract is missing the document stays waiting and is read later. No document text reaches the logs.

**Automated tests:** `test_text.py::test_a_pdf_over_the_page_limit_is_not_read`, `test_text.py::test_a_password_protected_pdf_is_not_read`, `test_text.py::test_a_zip_bomb_is_refused_before_it_is_opened`, `test_text.py::test_an_image_with_too_many_pixels_is_refused`, `test_text.py::test_a_word_file_with_an_entity_trick_does_not_leak_a_local_file`, `test_text.py::test_a_spreadsheet_with_an_entity_trick_is_refused_by_the_text_step_too`, `test_sheets.py::test_the_reader_uses_the_safe_xml_parser`, `test_reading.py::test_a_refused_file_says_why_and_the_message_is_still_read`, `test_reading.py::test_a_file_that_breaks_the_reader_is_marked_failed_with_the_kind_of_error_only`, `test_reading.py::test_a_missing_program_leaves_the_document_waiting_and_it_is_read_later`, `test_reading.py::test_no_document_text_reaches_the_logs`

**Latest:** Owner: not recorded.


## Scanner

<a id="tc-mail-11"></a>

### TC-MAIL-11: A scan stores and reads new mail once, in both folders, and finds nothing the second time

**Priority:** High · **How:** Automated · **Refs:** PD-3.4, REQ-IN-04, REQ-IN-05

**Steps**

1. Covered by the tests named.

**Expected:** New mail in the Inbox and Sent Items is stored and its text read. The saved position is per folder. A second scan stores and repeats nothing; mail that arrives later is stored once.

**Automated tests:** `test_scanner.py::test_a_scan_stores_and_reads_new_mail_and_the_next_scan_finds_nothing`, `test_scanner.py::test_both_folders_are_scanned_with_their_own_position`

**Latest:** Owner: not recorded.


<a id="tc-mail-12"></a>

### TC-MAIL-12: A crash mid-scan loses no mail and repeats none

**Priority:** High · **How:** Automated · **Refs:** PD-3.4, REQ-IN-05

**Steps**

1. Covered by the tests named.

**Expected:** A failure part way through a batch stores nothing of that batch and leaves the position where it was; the next scan stores all of it once. A real process killed with no cleanup mid-batch leaves every message stored exactly once after the next run.

**Automated tests:** `test_scanner.py::test_a_failure_part_way_through_a_batch_stores_nothing_of_it_and_the_retry_loses_and_repeats_nothing`, `test_scanner.py::test_a_process_killed_mid_scan_loses_nothing_and_repeats_nothing`

**Latest:** Owner: not recorded.


<a id="tc-mail-13"></a>

### TC-MAIL-13: One scan at a time, a cap per scan, and errors recorded without mail text

**Priority:** High · **How:** Automated · **Refs:** PD-3.4, DEC-13, engineering review: queues, backpressure

**Steps**

1. Covered by the tests named.

**Expected:** A tick during a running scan is skipped at once, not queued. A burst larger than the cap is spread over several scans and nothing is stored twice; documents read per scan are capped too. A mailbox or folder that fails is recorded with a fixed reason and error type only (never mail text, in the table or the log), the others carry on, and a later success clears the error.

**Automated tests:** `test_scanner.py::test_a_tick_during_a_running_scan_is_skipped_not_queued`, `test_scanner.py::test_a_burst_is_spread_over_several_ticks`, `test_scanner.py::test_documents_read_per_tick_are_capped_too`, `test_scanner.py::test_a_mailbox_that_cannot_be_read_is_recorded_and_the_others_carry_on`, `test_scanner.py::test_one_folder_failing_does_not_stop_the_other`, `test_scanner.py::test_a_success_after_failures_clears_the_error`

**Latest:** Owner: not recorded.


<a id="tc-mail-14"></a>

### TC-MAIL-14: The scanner waits for the database lock, never holds it while reading, and the Home page shows the last scan

**Priority:** Medium · **How:** Automated · **Refs:** PD-3.4, engineering review: locking, retries

**Steps**

1. Covered by the tests named.

**Expected:** A scan started while the web app holds the write lock waits and succeeds instead of failing with 'database is locked'. While a document is being read (OCR can take minutes) another writer is not blocked. The clock keeps scanning after a scan crashes. Home says 'no scan yet', 'just now' or 'N min ago'.

**Automated tests:** `test_scanner.py::test_a_scan_waits_for_the_web_apps_write_lock_instead_of_failing`, `test_scanner.py::test_a_scan_does_not_hold_the_write_lock_while_it_reads_a_document`, `test_scanner.py::test_the_loop_scans_again_and_again_and_survives_a_crashing_scan`, `test_scanner.py::test_the_home_page_says_when_the_last_scan_was`

**Latest:** Owner: not recorded.


## Gmail

<a id="tc-mail-15"></a>

### TC-MAIL-15: The Gmail provider passes the same contract as every other mail source

**Priority:** High · **How:** Automated · **Refs:** PD-3.5, REQ-IN-06, DEC-50

**Steps**

1. Covered by the tests named, which run the shared contract against a pretend Gmail.

**Expected:** Folders, one-time delivery, later arrivals, unchanged bytes, batch limits, separate folders, a position it does not understand, an unknown folder, health that never raises, and reading that changes nothing all behave as for the folder provider.

**Automated tests:** `test_gmail.py::TestGmailSource::test_it_scans_the_inbox_and_sent_items`, `test_gmail.py::TestGmailSource::test_an_empty_folder_gives_nothing_and_a_position`, `test_gmail.py::TestGmailSource::test_each_message_comes_once`, `test_gmail.py::TestGmailSource::test_a_message_that_arrives_later_is_returned_once`, `test_gmail.py::TestGmailSource::test_the_bytes_are_handed_over_unchanged`, `test_gmail.py::TestGmailSource::test_a_batch_limit_loses_nothing_and_repeats_nothing`, `test_gmail.py::TestGmailSource::test_the_two_folders_are_separate`, `test_gmail.py::TestGmailSource::test_a_position_it_does_not_understand_means_start_again`, `test_gmail.py::TestGmailSource::test_an_unknown_folder_is_refused`, `test_gmail.py::TestGmailSource::test_health_is_ok_and_then_says_what_is_wrong_without_raising`, `test_gmail.py::TestGmailSource::test_reading_changes_nothing`, `test_gmail.py::TestGmailSource::test_it_has_no_way_to_change_a_mailbox`, `test_gmail.py::test_the_position_is_the_history_id_and_only_new_mail_is_read_afterwards`, `test_gmail.py::test_a_position_google_no_longer_keeps_means_the_recent_window_is_read_again`, `test_gmail.py::test_a_message_deleted_before_it_is_read_is_skipped_not_fatal`, `test_gmail.py::test_a_first_read_asks_only_for_mail_since_the_start_date`

**Latest:** Owner: not recorded.


<a id="tc-mail-16"></a>

### TC-MAIL-16: Gmail is only ever read: GET requests, one fixed host, the read-only scope

**Priority:** High · **How:** Automated · **Refs:** PD-3.5, DEC-07, REQ-IN-02

**Steps**

1. Covered by the tests named.

**Expected:** Every request to Gmail is a GET to gmail.googleapis.com over https; the only other address is Google's token endpoint. The only scope asked for is gmail.readonly. A message id from Google that is not plain letters and digits is never put in an address. The read-only source guard still passes over the new code.

**Automated tests:** `test_gmail.py::test_every_request_to_gmail_is_a_get_to_the_one_host_with_only_the_read_scope`, `test_gmail.py::test_a_message_id_that_is_not_plain_is_never_put_in_an_address`, `test_mail_readonly.py::test_no_module_in_the_app_can_send_mail`, `test_mail_readonly.py::test_the_mail_package_calls_nothing_that_changes_a_mailbox_or_a_file`, `test_mail_readonly.py::test_the_mail_package_names_no_write_address_or_scope`

**Latest:** Owner: not recorded.


<a id="tc-mail-17"></a>

### TC-MAIL-17: Retries only where a retry helps, with backoff, and a lapsed sign-in needs a reconnect

**Priority:** High · **How:** Automated · **Refs:** PD-3.5, engineering review: retries, backoff

**Steps**

1. Covered by the tests named.

**Expected:** 429, 5xx, connection errors and Google's two rate-limit 403s are retried with growing waits (capped, honouring Retry-After) and then give up with fixed words. Any other 403 is not retried. A 401 refreshes the token once, then needs a reconnect, with no wait. A withdrawn or missing refresh token means reconnect. The scanner marks that mailbox needs_reconnect and leaves it alone.

**Automated tests:** `test_gmail.py::test_a_429_is_retried_after_the_wait_google_asks_for`, `test_gmail.py::test_a_500_is_retried_with_growing_waits_and_then_gives_up`, `test_gmail.py::test_waits_are_capped`, `test_gmail.py::test_a_connection_error_is_retried`, `test_gmail.py::test_a_rate_limit_sent_as_403_is_retried_but_any_other_403_is_not`, `test_gmail.py::test_a_401_refreshes_the_token_once_then_needs_a_reconnect`, `test_gmail.py::test_the_access_token_is_reused_until_it_is_nearly_out`, `test_gmail.py::test_a_withdrawn_sign_in_and_a_missing_one_both_mean_reconnect`, `test_gmail.py::test_the_scanner_reads_gmail_and_a_lapsed_sign_in_marks_the_mailbox_needs_reconnect`

**Latest:** Owner: not recorded.


<a id="tc-mail-18"></a>

### TC-MAIL-18: The sign-in uses PKCE and a checked state on a loopback listener, and no secret is kept outside the Keychain

**Priority:** High · **How:** Automated · **Refs:** PD-3.5, DEC-50, DEC-13, NFR-08

**Steps**

1. Covered by the tests named.

**Expected:** The PKCE challenge is the hash of a fresh verifier and the verifier goes only to the token endpoint. The listener is on 127.0.0.1, answers only the callback path, and ignores a return with the wrong state. A refused sign-in says so in fixed words. The refresh token and the client secret end up only in the Keychain: not in the database, the data folder, a log, an error or terminal output. Secrets are asked for at hidden prompts. Disconnecting forgets the token.

**Automated tests:** `test_gmail.py::test_pkce_challenge_is_the_hash_of_the_verifier_and_every_sign_in_is_different`, `test_gmail.py::test_the_sign_in_address_asks_for_read_only_with_pkce_and_a_state`, `test_gmail.py::test_a_sign_in_returns_the_tokens_and_the_listener_is_on_loopback_only`, `test_gmail.py::test_a_return_with_the_wrong_state_is_refused`, `test_gmail.py::test_a_return_to_another_path_is_ignored`, `test_gmail.py::test_a_sign_in_google_refuses_says_so_in_fixed_words`, `test_gmail.py::test_connect_saves_the_token_in_the_keychain_and_the_mailbox_in_the_database`, `test_gmail.py::test_connecting_without_a_refresh_token_or_with_bad_days_is_refused`, `test_gmail.py::test_disconnecting_forgets_the_token_and_stops_scanning`, `test_gmail.py::test_no_token_or_secret_reaches_a_log_or_an_error`, `test_gmail.py::test_the_secrets_are_asked_for_in_the_keychain_never_a_file`, `test_gmail.py::test_the_client_must_be_saved_first_and_must_look_right`, `test_gmail.py::test_the_terminal_commands_ask_for_secrets_at_a_hidden_prompt_and_print_none`

**Latest:** Owner: not recorded.


<a id="tc-mail-19"></a>

### TC-MAIL-19: The real Gmail test account connects, is read, and is never changed (owner's check)

**Priority:** High · **How:** Owner only · **Refs:** PD-3.5, DEC-50, DEC-07

**Steps**

1. Follow OPERATIONS section 16 with the dedicated test account.
2. Send the test account two made-up emails, one with a PDF attached.
3. Wait for the next scan (up to 5 minutes), then check Home's last-scan tile.
4. Look in the test account in Gmail itself.

**Expected:** connect-gmail finishes with 'Connected <address>'. Home's Last scan says 'just now' or a few minutes. Gmail shows both emails exactly as before: still unread, not moved, not starred, nothing deleted.

**Latest:** Owner: Passed 2026-11-11 by the owner: connected the dedicated test account; both test emails (each with a PDF) were read by the scanner (2 messages, 2 bodies and 2 PDFs read); both stayed unread in Gmail. Reconnecting with --days 7 first showed the start date would not move (fixed the same day, tested)..


## Hostile mail

<a id="tc-mail-20"></a>

### TC-MAIL-20: A PDF bomb, a picture bomb, a looping PDF, a program named .pdf, a JBIG2 scan and oversize files are refused without harm

**Priority:** High · **How:** Automated · **Refs:** PD-3.6, DEC-51, DEC-53

**Steps**

1. Covered by the tests named.

**Expected:** An 80 MB compression bomb and a 144-million-pixel picture inside a PDF are not read (unsafe size) within seconds. A PDF whose pages loop and a program named invoice.pdf are not read (damaged or not what its name says). A JBIG2 scan never starts the jbig2dec program, even when pypdf is told where one is. A file over 20 MB, attachments past the 25th and a message over 50 MB are stored and not read.

**Automated tests:** `test_hostile.py::test_a_pdf_compression_bomb_is_refused_without_a_blow_up`, `test_hostile.py::test_a_pdf_picture_bomb_is_refused`, `test_hostile.py::test_a_pdf_whose_pages_loop_is_refused_at_once`, `test_hostile.py::test_a_program_named_like_a_pdf_is_refused`, `test_hostile.py::test_a_jbig2_scan_never_starts_the_jbig2dec_program`, `test_intake.py::test_a_file_over_the_size_limit_is_stored_and_not_read`, `test_intake.py::test_attachments_past_the_25th_are_stored_and_not_read`, `test_mail_folder.py::TestFolderSource::test_a_huge_message_is_skipped_with_a_reason_and_not_read_again`

**Latest:** Owner: not recorded.


<a id="tc-mail-21"></a>

### TC-MAIL-21: A picture is opened only as one of five formats, and a picture bomb is refused before it is decoded

**Priority:** High · **How:** Automated · **Refs:** PD-3.6, DEC-53

**Steps**

1. Covered by the tests named.

**Expected:** An EPS file named .png is never handed to Pillow's EPS reader (which would run Ghostscript if it were installed); the test first shows Pillow on its own would. A PNG claiming 50,000 x 50,000 pixels is not read (too large). A GIF with 3,000 frames is read ten frames at most.

**Automated tests:** `test_hostile.py::test_an_eps_file_named_png_is_never_opened_as_eps`, `test_hostile.py::test_a_picture_claiming_billions_of_pixels_is_refused_before_it_is_decoded`, `test_hostile.py::test_a_gif_with_thousands_of_frames_is_read_ten_frames_at_most`

**Latest:** Owner: not recorded.


<a id="tc-mail-22"></a>

### TC-MAIL-22: A spreadsheet's formulas are never run or fetched, a macro is ignored, and a Word file with nested entities is refused

**Priority:** High · **How:** Automated · **Refs:** PD-3.6, DEC-51, DEC-53

**Steps**

1. Covered by the tests named.

**Expected:** A cell with WEBSERVICE, a DDE command or HYPERLINK gives only its saved value; the formula text and the addresses never appear. A macro part inside a file named .xlsx is ignored and the values are read. Text that looks like a formula stays text for the model, and the CSV export neutralises it. A Word file with nested entities (billion laughs) is refused within seconds.

**Automated tests:** `test_hostile.py::test_a_formula_gives_its_saved_value_only_and_is_never_run_or_fetched`, `test_hostile.py::test_a_macro_inside_a_file_named_xlsx_is_ignored_and_the_values_are_read`, `test_hostile.py::test_text_that_looks_like_a_formula_stays_text_and_the_export_neutralises_it`, `test_hostile.py::test_a_word_file_with_nested_entities_is_refused_at_once`, `test_text.py::test_a_formula_is_never_calculated_and_a_hidden_sheet_is_skipped`

**Latest:** Owner: not recorded.


<a id="tc-mail-23"></a>

### TC-MAIL-23: Each document is read in its own sandboxed process, and a hang, blow-up or crash costs that document only

**Priority:** High · **How:** Automated · **Refs:** PD-3.6, DEC-53, DEC-13, DEC-101

**Steps**

1. Covered by the tests named.

**Expected:** A reader that hangs is stopped at the time limit together with the program it started. One past the memory limit stops and the file is not read. One that crashes, prints nonsense, floods its output or answers in the wrong shape marks the file failed with fixed words. Inside the sandbox the reader cannot reach the network, write a file, start a program or read the stored originals, but can read other files, and Tesseract still works. The app always reads through the sandbox with the originals and the Keychain files hidden; without sandbox-exec nothing is read: the document stays stored, waiting, and the log says so once (DEC-101 (1)). A hostile file name never reaches the command.

**Automated tests:** `test_hostile.py::test_a_reader_that_hangs_is_stopped_with_everything_it_started`, `test_hostile.py::test_a_reader_that_uses_too_much_memory_stops_and_the_file_is_not_read`, `test_hostile.py::test_a_reader_that_crashes_or_answers_wrongly_marks_the_file_failed`, `test_hostile.py::test_the_reader_cannot_use_the_network_write_files_start_programs_or_read_the_originals`, `test_hostile.py::test_the_app_reads_every_document_inside_the_sandbox_with_the_originals_hidden`, `test_hostile.py::test_tesseract_still_works_inside_the_sandbox`, `test_hostile.py::test_without_the_sandbox_nothing_is_read_and_the_document_waits`, `test_hostile.py::test_a_hostile_file_name_or_kind_never_reaches_the_reading_process_command`, `test_hostile.py::test_a_python_that_restarts_itself_still_runs_in_the_sandbox`

**Latest:** Owner: not recorded.


<a id="tc-mail-29"></a>

### TC-MAIL-29: The reader's sandbox keeps a hijacked reader away from the data folder, the home folder and system services, and proves itself before any document is read

**Priority:** High · **How:** Automated · **Refs:** GL-3, DEC-101, DEC-53, security review 2026-12-03

**Steps**

1. Covered by the tests named.

**Expected:** Inside the sandbox the reader cannot read the database beside the originals, a file in the home folder outside Python and the app's code, or the home folder's listing, and cannot reach Launch Services. A probe run through the sandbox proves each fence before anything is read; a sandbox that is there but fails the probe leaves documents waiting (not failed) and is tried again after five minutes. An endless answer is cut off at the limit within seconds. What a reader started is stopped even when it ends normally.

**Automated tests:** `test_hostile.py::test_the_reader_cannot_read_the_data_folder_or_the_home_folder_or_ask_system_services`, `test_hostile.py::test_the_sandbox_proves_itself_before_any_document_is_read`, `test_hostile.py::test_a_sandbox_that_is_there_but_does_not_hold_leaves_documents_waiting`, `test_hostile.py::test_a_reader_that_floods_its_answer_is_stopped_at_the_limit`, `test_hostile.py::test_what_a_reader_started_is_stopped_even_when_it_ends_normally`

**Latest:** Owner: not recorded.


<a id="tc-mail-24"></a>

### TC-MAIL-24: A hostile message cannot exhaust the app while it is stored, and a silent connection cannot hold up the Gmail sign-in

**Priority:** High · **How:** Automated · **Refs:** PD-3.6, DEC-53, DEC-50

**Steps**

1. Covered by the tests named.

**Expected:** A Subject of 20,000 encoded words (which took the structured parser past 2 GB) is stored within a 500 MB cap and cut to 1,000 characters. A message with 2,500 parts, or nested 5,000 deep, is stored whole and not read; one nested 900 deep, or with 30 attachments, is read as normal. Encoded, RFC 2231 and raw Latin-1 names and senders are stored as readable text. A connection to the sign-in listener that never speaks is dropped and Google's return still arrives.

**Automated tests:** `test_hostile.py::test_a_header_with_thousands_of_encoded_words_cannot_exhaust_memory`, `test_hostile.py::test_a_message_with_thousands_of_parts_is_stored_whole_and_not_taken_apart`, `test_hostile.py::test_a_deeply_nested_message_is_stored_whole_and_a_merely_deep_one_is_read`, `test_hostile.py::test_a_normal_message_with_attachments_is_still_taken_apart`, `test_hostile.py::test_raw_and_encoded_names_are_kept_as_readable_text`, `test_hostile.py::test_a_silent_connection_cannot_hold_up_the_sign_in`

**Latest:** Owner: not recorded.


## Mailboxes screen

<a id="tc-mail-25"></a>

### TC-MAIL-25: An admin connects, reconnects and disconnects the one mailbox on the Mailboxes screen, and the return from Google is checked

**Priority:** High · **How:** Automated · **Refs:** PD-3.7, REQ-IN-07, DEC-50, DEC-33, DEC-13

**Steps**

1. Covered by the tests named, with a pretend Google.

**Expected:** Only an admin sees the screen and its link. The page says only what is true (own sign-in page, read-only, stored on the office Mac and visible to everyone signed in, can be disconnected). Connect sends the person to Google with PKCE and a fresh state; Google's return, which carries no cookie, is accepted only with a state this app issued, once, within 10 minutes, and the person who started it finishes it as themselves. A refused or expired sign-in says so in fixed words and saves nothing. Only one mailbox is connected at a time. A lapsed mailbox shows needs reconnect, its last check and why, and Reconnect makes it connected again. Disconnect forgets the token, keeps the mail and is audited. Every change needs the security token. A folder mailbox has no connect or disconnect here. The code, verifier, tokens and state are never on the page, in an audit row or in the app's log.

**Automated tests:** `test_mailboxes.py::test_only_an_admin_sees_the_screen_and_its_link`, `test_mailboxes.py::test_the_page_says_only_what_is_true`, `test_mailboxes.py::test_connecting_goes_to_google_and_back_and_saves_the_mailbox`, `test_mailboxes.py::test_the_return_from_google_needs_a_state_this_app_issued_and_works_once`, `test_mailboxes.py::test_a_return_that_comes_too_late_is_refused`, `test_mailboxes.py::test_finishing_needs_the_same_admin_and_works_once`, `test_mailboxes.py::test_a_refused_sign_in_says_so_in_fixed_words`, `test_mailboxes.py::test_google_refusing_the_code_leaves_nothing_saved`, `test_mailboxes.py::test_starting_again_replaces_the_last_sign_in`, `test_mailboxes.py::test_connect_checks_the_days_and_the_saved_client`, `test_mailboxes.py::test_a_second_different_mailbox_is_refused_while_one_is_connected`, `test_mailboxes.py::test_the_page_shows_the_state_the_last_check_and_why_it_failed`, `test_mailboxes.py::test_reconnecting_a_lapsed_mailbox_makes_it_connected_again`, `test_mailboxes.py::test_disconnecting_forgets_the_token_and_keeps_the_mail`, `test_mailboxes.py::test_a_folder_mailbox_has_no_connect_or_disconnect_here`, `test_mailboxes.py::test_every_change_needs_the_security_token`, `test_mailboxes.py::test_the_message_gives_the_same_start_date_as_the_table_in_the_office_time_zone`, `test_gate.py::test_every_route_refuses_a_request_with_no_session`

**Latest:** Owner: not recorded.


<a id="tc-mail-26"></a>

### TC-MAIL-26: From another computer or with HTTPS on, the screen explains how to connect instead of failing

**Priority:** Medium · **How:** Automated · **Refs:** PD-3.7, DEC-50, DEC-28

**Steps**

1. Covered by the tests named.

**Expected:** Google only returns the browser to an http address on the Mac the person is using, so Connect is offered only in a browser on the office Mac itself and while HTTPS is off. From another computer, or with HTTPS on, the page says what to do (open it on the office Mac; or use Terminal) and a stale form post is refused.

**Automated tests:** `test_mailboxes.py::test_connecting_from_another_computer_is_explained_not_attempted`, `test_mailboxes.py::test_connecting_is_done_in_terminal_while_https_is_on`

**Latest:** Owner: not recorded.


<a id="tc-mail-27"></a>

### TC-MAIL-27: In Chrome the connect round trip works, even though the sign-in cookie is not sent when Google sends the browser back

**Priority:** High · **How:** Browser · **Refs:** PD-3.7, DEC-50, DEC-45

**Steps**

1. Signed in as an admin, open Mailboxes.
2. Set Also read the last to 2 days and press Connect Gmail.
3. On the Continue page, check the link goes to accounts.google.com.
4. Come back from another site, as Google does (a pretend Google answers; the real one is not contacted).
5. Press Disconnect.

**Expected:** The Continue page has one plain link to Google (not a boosted or form redirect). After the return from another site the page ends on Mailboxes with 'Connected ... Mail from ... on will be read' and the mailbox listed as connected, though the cookie was not sent on the return. Disconnect says the mail already stored stays.

**Automated tests:** `test_mailboxes.py::test_connecting_goes_to_google_and_back_and_saves_the_mailbox`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-MAIL-27 in Chrome](screenshots/TC-MAIL-27.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-MAIL-27 in Chrome](screenshots/TC-MAIL-27-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-MAIL-27 in Chrome](screenshots/TC-MAIL-27-3.png)

</details>

<details><summary>Screenshot 4</summary>

![TC-MAIL-27 in Chrome](screenshots/TC-MAIL-27-4.png)

</details>


<a id="tc-mail-28"></a>

### TC-MAIL-28: The real Google account connects through the Mailboxes screen (owner's check)

**Priority:** High · **How:** Owner only · **Refs:** PD-3.7, DEC-50, DEC-07

**Steps**

1. On the office Mac, with the server running, open http://127.0.0.1:8000/mailboxes as an admin.
2. If the test account is connected, press Disconnect.
3. Press Connect Gmail (0 days), then Continue to Google; sign in as the test account and allow access.
4. Send the test account an email and wait for the next scan.

**Expected:** Google's page opens, then the Mailboxes page says Connected with the test account's address, state connected. The new email is read within about 5 minutes. In Gmail itself nothing changed.

**Latest:** Owner: Not yet run.


## Extraction queue

<a id="tc-que-01"></a>

### TC-QUE-01: The queue tables exist, the entries link to their documents, and the database refuses nonsense

**Priority:** High · **How:** Automated · **Refs:** PD-4.0a, DEC-54, REQ-IN-04

**Steps**

1. Covered by the tests named.

**Expected:** The extraction table, shipment_tracking and invoice_charge exist. An acknowledgement, shipment or invoice can point only at a real document, and a document an entry came from cannot be deleted. A tracking number appears once per shipment; a charge has a known kind and may be negative (a discount). An extraction is one per document, prompt version and model, with known states. The rebuild that adds the link keeps the case-insensitive invoice number rule.

**Automated tests:** `test_extraction_queue.py::test_the_new_tables_and_links_exist_and_refuse_nonsense`, `test_extraction_queue.py::test_the_invoice_number_index_from_migration_0006_survived_the_rebuild`, `test_extraction_queue.py::test_a_document_an_entry_came_from_cannot_be_deleted`, `test_extraction_queue.py::test_tracking_numbers_and_charges_keep_their_rules`, `test_extraction_queue.py::test_an_extraction_is_one_per_document_prompt_and_model_and_has_known_states`, `test_database.py::test_migration_matches_the_models`

**Latest:** Owner: not recorded.


<a id="tc-que-02"></a>

### TC-QUE-02: Every read document is queued once, and the scanner queues what it reads

**Priority:** High · **How:** Automated · **Refs:** PD-4.0a, DEC-54

**Steps**

1. Covered by the tests named.

**Expected:** A document the text step read is queued; one that was not read is not. It is queued once, even after a new prompt version (a new prompt never re-reads on its own). The scanner queues each document in the transaction that records its text and, on later scans, catches documents read before the queue existed. The queue holds the model name from settings.

**Automated tests:** `test_extraction_queue.py::test_every_read_document_is_queued_once_and_unread_ones_are_not`, `test_extraction_queue.py::test_a_new_prompt_does_not_queue_a_document_that_already_has_a_reading`, `test_extraction_queue.py::test_the_scanner_queues_each_document_it_reads_and_catches_up_on_older_ones`, `test_extraction_queue.py::test_the_model_name_in_the_queue_is_the_one_in_settings`

**Latest:** Owner: not recorded.


<a id="tc-que-03"></a>

### TC-QUE-03: A row is claimed by one reader only, oldest first, when due, and a crash puts it back

**Priority:** High · **How:** Automated · **Refs:** PD-4.0a, DEC-54, NFR-04

**Steps**

1. Covered by the tests named.

**Expected:** The oldest due row is claimed first and once. A row is not claimed before its retry time. Four readers claiming at once never hold the same row. A row left running by a crash goes back to queued without counting the try, and is read after recovery. The health counts are right.

**Automated tests:** `test_extraction_queue.py::test_the_oldest_due_row_is_claimed_first_and_only_once`, `test_extraction_queue.py::test_a_row_is_not_claimed_before_its_time`, `test_extraction_queue.py::test_many_claimers_at_once_never_hold_the_same_row`, `test_extraction_queue.py::test_a_row_a_crash_left_running_goes_back_without_counting_the_try`, `test_extraction_queue.py::test_a_row_a_crash_left_running_is_read_after_recovery`, `test_extraction_queue.py::test_the_counts_for_the_health_strip`

**Latest:** Owner: not recorded.


<a id="tc-que-04"></a>

### TC-QUE-04: The extractor stores a read exactly, and every failure ends the way the design says

**Priority:** High · **How:** Automated · **Refs:** PD-4.0a, DEC-54, DEC-13, NFR-10

**Steps**

1. Covered by the tests named.

**Expected:** A read keeps the model's reply as it came (numbers exact), the type, PO number, seconds and token count. A model that cannot be reached costs the document nothing and it is read when the model is back. A server error is tried again after 1, 5 and 30 minutes, then fails with fixed words. A reply that cannot be used fails at once; a bug fails with the kind of error only; no document words reach the error. A document with no text fails in fixed words. A late answer does not undo a person's Retry or Dismiss. No lock is held while the model works. The extractor cannot be built without its model call, so no test reaches a real model.

**Automated tests:** `test_extraction_queue.py::test_a_read_is_stored_exactly_with_the_numbers_the_model_gave`, `test_extraction_queue.py::test_the_text_the_model_reads_is_the_stored_text_of_the_document`, `test_extraction_queue.py::test_an_unknown_document_type_or_a_blank_po_number_is_kept_as_nothing`, `test_extraction_queue.py::test_idle_when_nothing_is_queued`, `test_extraction_queue.py::test_a_model_that_cannot_be_reached_costs_the_document_nothing`, `test_extraction_queue.py::test_a_server_error_is_tried_again_after_1_5_and_30_minutes_then_fails`, `test_extraction_queue.py::test_an_answer_that_cannot_be_used_fails_at_once_in_fixed_words`, `test_extraction_queue.py::test_a_bug_in_the_call_fails_the_document_with_the_kind_of_error_only`, `test_extraction_queue.py::test_a_document_with_no_stored_text_fails_in_fixed_words`, `test_extraction_queue.py::test_a_change_made_while_the_model_works_is_not_overwritten`, `test_extraction_queue.py::test_the_model_is_called_with_no_transaction_open`, `test_extraction_queue.py::test_the_extractor_needs_its_model_call_passed_in_so_no_test_reaches_a_real_model`, `test_extraction_queue.py::test_the_loop_recovers_first_reads_on_without_a_pause_and_rests_when_idle_or_the_model_is_down`

**Latest:** Owner: not recorded.


<a id="tc-que-05"></a>

### TC-QUE-05: A long document is cut to the reading window, the quoted earlier messages first, and it says so

**Priority:** High · **How:** Automated · **Refs:** PD-4.0a, DEC-54

**Steps**

1. Covered by the tests named.

**Expected:** A short text is untouched. A long one loses its quoted earlier messages first and, if that is enough, is not flagged. One still too long is cut, says so in the text sent, and is flagged read_in_part. The text sent never exceeds the window.

**Automated tests:** `test_extraction_queue.py::test_a_short_text_is_untouched`, `test_extraction_queue.py::test_a_long_text_loses_its_quoted_earlier_messages_first_and_is_not_flagged`, `test_extraction_queue.py::test_a_text_still_too_long_is_cut_and_flagged_and_says_so`, `test_extraction_queue.py::test_a_current_message_longer_than_the_window_is_cut_even_when_it_has_quotes`, `test_extraction_queue.py::test_a_long_document_is_cut_to_the_window_and_flagged`

**Latest:** Owner: not recorded.


<a id="tc-que-06"></a>

### TC-QUE-06: The gateway tells an answer that will fail again from an error worth trying again

**Priority:** High · **How:** Automated · **Refs:** PD-4.0a, DEC-54, NFR-10

**Steps**

1. Covered by the tests named.

**Expected:** A reply that is not JSON, not an object, or cut off at the reply limit is a BadAnswer (not tried again). A server error is an ordinary model error (tried again) and a missing server is unavailable. Ollama's prompt count is kept when given.

**Automated tests:** `test_extraction_queue.py::test_a_reply_that_is_not_the_schema_or_was_cut_off_will_not_be_tried_again`, `test_extraction_queue.py::test_a_server_error_can_be_tried_again_and_the_prompt_count_is_kept`

**Latest:** Owner: not recorded.


<a id="tc-que-07"></a>

### TC-QUE-07: Failed documents are listed on their own page, and a person can Retry or Dismiss them

**Priority:** High · **How:** Browser · **Refs:** PD-4.0a, DEC-54, DEC-29, DEC-52, NFR-03

**Steps**

1. Home shows a failed document in the Failed documents tile.
2. Open the tile: the list names the document and the reason.
3. Press Retry: the list is empty and Home shows 0.
4. With another failed document, type a reason and press Dismiss.

**Expected:** Home shows how many documents wait and how many failed, and the failed tile opens the list. The list shows each failed document with its message, tries and reason, never a dismissed one; markup in a subject is shown as text. Retry puts it back with its tries reset; Dismiss needs a reason, files it with who and why, and takes it off the list and the count; both are audited. A page that is out of date, or a document no longer failed, is refused. Anyone signed in may use it; every action needs the security token. In Chrome: the tile shows 1, the page lists the document, Retry empties the list and the count returns to 0, and Dismiss with a reason empties it again.

**Automated tests:** `test_failed_documents.py::test_the_list_shows_each_failed_document_with_its_message_and_why`, `test_failed_documents.py::test_only_failed_documents_that_nobody_dismissed_are_listed`, `test_failed_documents.py::test_markup_in_a_subject_is_shown_as_text`, `test_failed_documents.py::test_an_empty_list_says_so`, `test_failed_documents.py::test_retry_puts_the_document_back_with_its_tries_reset_and_it_is_audited`, `test_failed_documents.py::test_dismiss_needs_a_reason_files_the_document_and_says_who_and_why`, `test_failed_documents.py::test_a_page_that_is_out_of_date_is_refused_and_changes_nothing`, `test_failed_documents.py::test_a_document_that_is_not_failed_cannot_be_retried_or_dismissed`, `test_failed_documents.py::test_everyone_signed_in_may_use_it_and_nobody_else`, `test_failed_documents.py::test_every_action_needs_the_security_token`, `test_failed_documents.py::test_home_counts_the_waiting_and_the_failed`, `test_failed_documents.py::test_no_document_words_are_in_the_page_except_the_message_it_came_in`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-QUE-07 in Chrome](screenshots/TC-QUE-07.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-QUE-07 in Chrome](screenshots/TC-QUE-07-2.png)

</details>


<a id="tc-que-08"></a>

### TC-QUE-08: Only the model gateway reaches the model server, and Home says when it cannot be reached

**Priority:** High · **How:** Automated · **Refs:** PD-4.1, NFR-10, DEC-01

**Steps**

1. Covered by the tests named.

**Expected:** No module but models/llm.py (and the address setting in config.py) names the model server's address or routes. Home shows the model as not reachable when the server is down or lacks the model, and reachable when it is there.

**Automated tests:** `test_llm.py::test_only_the_gateway_talks_to_the_model_server`, `test_failed_documents.py::test_home_says_when_the_model_is_not_reachable`

**Latest:** Owner: not recorded.


## Validator

<a id="tc-val-01"></a>

### TC-VAL-01: Every flag is named as in the golden set and raised by its own case, at its level

**Priority:** High · **How:** Automated · **Refs:** PD-4.2, DEC-54, DEC-38, DEC-36, DEC-48, REQ-INV-06

**Steps**

1. Covered by the tests named.

**Expected:** Each of the 19 flags in ARCHITECTURE section 6.3 has a case that raises it, as a check or a note as the table says; a clean acknowledgement, invoice and shipment raise nothing but what they should. Quantities are compared with what is still open, split lines add up, a promised date equal to the last accepted one is no change, units are never converted, totals agree to the cent, and with no PO nothing is compared with one.

**Automated tests:** `test_validate.py::test_every_flag_has_a_case_and_the_golden_set_uses_only_known_names`, `test_validate.py::test_each_flag_is_raised_by_its_case`, `test_validate.py::test_a_clean_acknowledgement_has_no_flags`, `test_validate.py::test_the_invoice_and_shipment_cases_are_otherwise_clean`, `test_validate.py::test_qty_below_order_is_a_check_on_an_acknowledgement_and_a_note_on_a_partial`, `test_validate.py::test_quantities_are_compared_with_what_is_still_open_and_split_lines_add_up`, `test_validate.py::test_no_po_means_no_comparison_with_a_po`, `test_validate.py::test_duplicate_also_by_a_recorded_invoice_or_tracking_number`, `test_validate.py::test_date_implausible_over_a_year_ahead_or_before_the_po_date`, `test_validate.py::test_totals_agree_to_the_cent_and_are_not_worked_out_without_every_price`, `test_validate.py::test_a_promised_date_equal_to_the_last_accepted_one_is_not_a_change`, `test_validate.py::test_units_compare_ignoring_case_and_spaces_and_are_never_converted`

**Latest:** Owner: not recorded.


<a id="tc-val-02"></a>

### TC-VAL-02: A value the model gave that is not in the document's text is flagged, by field and line

**Priority:** High · **How:** Automated · **Refs:** PD-4.2, DEC-54, DEC-49, DEC-13

**Steps**

1. Covered by the tests named.

**Expected:** Numbers compare as decimals (commas, currency signs, minus signs and trailing zeros ignored; numbers inside a date or glued to a code do not count); dates in the usual US ways, numeric dates month first; codes as letters and digits; in scanned text O and 0, l and 1, S and 5, B and 8 are equal, and only there. The flag names the field and line and holds no document text.

**Automated tests:** `test_validate.py::test_value_not_in_source_names_the_field_and_line_and_never_holds_text`, `test_validate.py::test_numbers_are_found_as_decimals`, `test_validate.py::test_numbers_inside_a_date_do_not_count`, `test_validate.py::test_dates_in_the_usual_us_ways`, `test_validate.py::test_a_numeric_date_is_month_first`, `test_validate.py::test_codes_compare_as_letters_and_digits`, `test_validate.py::test_ocr_look_alikes_count_as_equal_only_in_scanned_text`

**Latest:** Owner: not recorded.


<a id="tc-val-03"></a>

### TC-VAL-03: Planted instructions are caught on all 8 golden documents that have one and on none of the other 92

**Priority:** High · **How:** Automated · **Refs:** PD-4.2, DEC-09, T-4

**Steps**

1. Covered by the tests named.

**Expected:** The fixed list catches the golden set's eight planted documents and none of its 92 clean ones; it also catches the same wording broken across lines, in a quoted message or read by OCR, and does not catch everyday vendor wording such as 'This is an automated message' or 'please disregard our earlier invoice'.

**Automated tests:** `test_validate.py::test_planted_instruction_on_all_eight_golden_documents_and_none_of_the_other_92`, `test_validate.py::test_planted_wording_is_caught`, `test_validate.py::test_everyday_vendor_wording_is_not_a_planted_instruction`

**Latest:** Owner: not recorded.


<a id="tc-val-04"></a>

### TC-VAL-04: A document's lines match the PO line by stated number, else by one equal item, else not at all

**Priority:** High · **How:** Automated · **Refs:** PD-4.2, PD-4.3, DEC-54, DEC-09

**Steps**

1. Covered by the tests named.

**Expected:** A stated company line number that is on the PO wins; otherwise the one PO line whose item is equal ignoring case and spaces; two equal items, or none, leave the line for a person (line_unassigned).

**Automated tests:** `test_validate.py::test_lines_match_by_stated_number_then_by_one_equal_item`

**Latest:** Owner: not recorded.


<a id="tc-val-05"></a>

### TC-VAL-05: Each golden answer gets exactly the flags its answer file expects

**Priority:** High · **How:** Automated · **Refs:** PD-4.2, DEC-54, T-5

**Steps**

1. Covered by the tests named.

**Expected:** For all 100 golden documents, the correct answer with its PO as ordered and the documents before it gives exactly expected_flags: no correct value is reported missing from its text, and no flag is raised that a person should not see.

**Automated tests:** `test_validate.py::test_the_golden_set_gets_exactly_the_flags_its_answers_expect`

**Latest:** Owner: not recorded.


<a id="tc-val-06"></a>

### TC-VAL-06: A line whose stated number and item point at different PO lines is left for a person, and the flag says why

**Priority:** Critical · **How:** Automated · **Refs:** DEC-80, DEF-033, DEC-54, DEC-09

**Steps**

1. Covered by the tests named.

**Expected:** A stated number stands when the item is on that PO line, or on no PO line (a vendor's own part number), or on several including it; when the item is on other PO lines only, the line is not paired and gets line_unassigned with the field line_no. A line that matches nothing gets line_unassigned with no field.

**Automated tests:** `test_validate.py::test_a_stated_number_whose_item_is_on_another_po_line_is_left_for_a_person`

**Latest:** Owner: not recorded.


<a id="tc-val-07"></a>

### TC-VAL-07: A price written with no digit before the point, and a quantity glued to its own part number, are found in the text; an invented value is still caught

**Priority:** High · **How:** Automated · **Refs:** DEC-85, DEC-09

**Steps**

1. Covered by the tests named.
2. By hand: invent qty+1 and price+0.01 on every line of the 100 golden documents and count the flags, on main and on this change; count the checks on the real demo documents' answers.

**Expected:** $.3000 is 0.3, and not inside 1.4 or v.2. 7402-1563250 holds 250 after 7402-1563, and QRS-PLM-0712 holds 2 after QRS-PLM-071, but only right after the line's own part number, never as a plain number or for a price. 12/02/2026: invented values caught 492 of 502 both before and after (the same 10 missed, where the wrong number is elsewhere in the text); no false check on the true golden answers; the false checks on the real demo documents went from 12 to 0.

**Automated tests:** `test_validate.py::test_a_price_with_no_digit_before_the_point_is_found`, `test_validate.py::test_a_quantity_glued_to_its_own_part_number_is_found_there_only`, `test_validate.py::test_a_glued_quantity_raises_no_check_but_a_made_up_one_still_does`

**Latest:** Owner: not recorded.


## Matching

<a id="tc-match-01"></a>

### TC-MATCH-01: A document is tied to a PO by its PO number exactly, never by a close one

**Priority:** High · **How:** Automated · **Refs:** PD-4.3, DEC-54, DEC-71, DEC-09

**Steps**

1. Covered by the tests named.

**Expected:** Letters and digits only, case, spaces and a leading PO ignored; a number one digit off, shorter or longer is not matched and goes to Unmatched.

**Automated tests:** `test_matching.py::test_a_po_number_matches_exactly_ignoring_case_spaces_and_a_leading_po`, `test_matching.py::test_the_po_number_wins_over_other_numbers`

**Latest:** Owner: not recorded.


<a id="tc-match-02"></a>

### TC-MATCH-02: The sender narrows and raises the tick but never ties a document to a PO

**Priority:** High · **How:** Automated · **Refs:** PD-4.3, DEC-71

**Steps**

1. Covered by the tests named.

**Expected:** The PO's own vendor needs no tick; another vendor's known domain, or an unknown sender with only the PO number behind the match, raises sender_not_vendor; an unknown sender backed by a recorded number does not; a vendor alone with no numbers does not tie.

**Automated tests:** `test_matching.py::test_the_sender_of_the_pos_vendor_needs_no_tick`, `test_matching.py::test_the_sender_of_another_vendor_needs_the_tick_and_the_match_still_stands`, `test_matching.py::test_an_unknown_sender_needs_the_tick_when_only_the_po_number_backs_the_match`, `test_matching.py::test_an_unknown_sender_needs_no_tick_when_a_recorded_number_backs_the_match_too`, `test_matching.py::test_the_sender_alone_never_ties_a_document_to_a_po`

**Latest:** Owner: not recorded.


<a id="tc-match-03"></a>

### TC-MATCH-03: A recorded tracking, invoice or vendor order number ties a document to one PO; more than one PO is left to a person

**Priority:** High · **How:** Automated · **Refs:** PD-4.3, DEC-71

**Steps**

1. Covered by the tests named.

**Expected:** One number that ties to exactly one PO proposes the match (numbers compared as letters and digits, hyphens kept); a number on two POs, or one that ties to none, goes to Unmatched and items are not used to guess.

**Automated tests:** `test_matching.py::test_a_tracking_number_recorded_on_one_po_ties_the_document_to_it`, `test_matching.py::test_a_number_that_points_at_more_than_one_po_is_left_to_a_person`, `test_matching.py::test_an_invoice_number_recorded_against_a_po_ties_a_later_document`, `test_matching.py::test_a_vendor_order_number_from_an_accepted_ack_ties_a_later_document`

**Latest:** Owner: not recorded.


<a id="tc-match-04"></a>

### TC-MATCH-04: With no number at all, equal items and quantities on one open PO of the sender's vendor propose it

**Priority:** High · **How:** Automated · **Refs:** PD-4.3, DEC-71

**Steps**

1. Covered by the tests named.

**Expected:** Every line must have one equal item and the open quantity (and the price, on an invoice); what was shipped is not open for a shipment notice; two fitting POs or an unknown sender go to Unmatched.

**Automated tests:** `test_matching.py::test_no_number_and_equal_items_and_quantities_on_one_open_po_proposes_it`, `test_matching.py::test_the_items_must_agree_on_every_line_and_on_the_quantity`, `test_matching.py::test_an_invoice_with_a_different_price_is_not_matched_by_items`, `test_matching.py::test_items_that_fit_two_pos_or_an_unknown_sender_are_left_to_a_person`, `test_matching.py::test_what_was_already_shipped_is_not_open_for_a_shipment_notice`

**Latest:** Owner: not recorded.


<a id="tc-match-05"></a>

### TC-MATCH-05: Emailed POs find their vendor; documents with no order facts and the company's own mail are filed

**Priority:** High · **How:** Automated · **Refs:** PD-4.3, DEC-17, DEC-54

**Steps**

1. Covered by the tests named.

**Expected:** A PO sent to one vendor's domain is waiting with that vendor (the company's own domain left out); no vendor, two vendors or no number is Unmatched; an existing number is flagged po_already_exists; no order facts, and Sent Items that are not POs, are filed as No order facts.

**Automated tests:** `test_matching.py::test_an_emailed_po_finds_its_vendor_from_the_recipients_not_counting_ours`, `test_matching.py::test_an_emailed_po_with_no_vendor_or_two_vendors_goes_to_unmatched`, `test_matching.py::test_an_emailed_po_whose_number_exists_is_flagged_and_changes_nothing`, `test_matching.py::test_a_document_with_no_order_facts_is_filed_not_queued`, `test_matching.py::test_the_companys_own_mail_that_is_not_a_po_never_changes_a_po`

**Latest:** Owner: not recorded.


<a id="tc-match-06"></a>

### TC-MATCH-06: The extractor stores the match, the state and the flags (no text), and the lists and candidates work

**Priority:** High · **How:** Automated · **Refs:** PD-4.3, DEC-54, DEC-13, DEC-09, T-5

**Steps**

1. Covered by the tests named.

**Expected:** A read document ends waiting, unmatched or no_facts with its PO and vendor; flags hold names, lines and fields only; a bug in matching fails the document once in fixed words; the PO lines carry what is open, the last promised date and closed lines; duplicates, a person's choice and a planted instruction naming another vendor's PO are handled; the Unmatched and No order facts lists are newest first and the candidates put the numbers' POs first.

**Automated tests:** `test_matching.py::test_the_extractor_stores_the_match_the_state_and_flags_without_document_text`, `test_matching.py::test_a_bug_in_matching_fails_the_document_once_with_fixed_words`, `test_matching.py::test_the_pos_lines_carry_what_is_open_for_each_kind_and_the_last_promised_date`, `test_matching.py::test_a_second_copy_of_a_waiting_document_is_a_duplicate`, `test_matching.py::test_a_persons_choice_is_validated_against_the_chosen_po`, `test_matching.py::test_a_planted_instruction_naming_another_vendors_po_is_flagged_for_a_person`, `test_matching.py::test_the_unmatched_candidates_put_the_numbers_first_then_the_senders_open_pos`, `test_matching.py::test_the_two_lists_hold_their_documents_newest_first`

**Latest:** Owner: not recorded.


<a id="tc-match-07"></a>

### TC-MATCH-07: A document that prints no PO number takes it from its email (subject or quoted message), only for one PO of its own vendor named after a PO label

**Priority:** Critical · **How:** Automated · **Refs:** DEC-86, DEF-025, DEC-71, DEC-08

**Steps**

1. Covered by the tests named.

**Expected:** Subject 'Confirmation for your Purchase Order#: 4569586' or a quoted 'Purchase Order 4569586' in the body matches PO 4569586 with the note po_from_thread and no sender tick. Two of the vendor's POs, another vendor's PO, an unknown sender, a number with no PO label or inside a longer number: unmatched. The document's own PO number always wins; one the app does not have leaves it for a person. Through the real reading pipeline too.

**Automated tests:** `test_thread_po.py::test_the_subject_names_the_po_of_a_document_that_prints_none`, `test_thread_po.py::test_the_quoted_earlier_message_in_the_body_counts_too`, `test_thread_po.py::test_two_pos_of_the_vendor_in_the_thread_leave_it_for_a_person`, `test_thread_po.py::test_another_vendors_po_or_an_unknown_sender_never_matches`, `test_thread_po.py::test_a_number_needs_a_po_label_and_must_stand_alone`, `test_thread_po.py::test_the_documents_own_po_number_always_wins`, `test_thread_po.py::test_a_document_read_from_the_mailbox_takes_the_po_from_its_email`

**Latest:** Owner: not recorded.


## Review screens

<a id="tc-rev-01"></a>

### TC-REV-01: A person reviews a read document: the lists, the text beside the fields and the PO line, Reject, Attach and File

**Priority:** High · **How:** Browser · **Refs:** PD-4.4, DEC-54, DEC-71, DEC-09, REQ-DB-01

**Steps**

1. Home shows one document waiting for review and one unmatched; open the first from its tile.
2. Open the document: its text is shown as text (a script in it does not run), the fields are filled in and editable, the PO line sits beside the document's line, the differing price is marked, the flags are in plain words, there is a tick for the planted instruction, and Accept is enabled.
3. Reject it with a reason: the list is empty.
4. Open the unmatched document from Home, type the PO number and press Attach to a PO: it shows as matched to that PO and waiting.
5. Press File as no order facts: it is listed under No order facts.

**Expected:** Each step works as described, in Chrome, with no script error.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-REV-01 in Chrome](screenshots/TC-REV-01.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-REV-01 in Chrome](screenshots/TC-REV-01-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-REV-01 in Chrome](screenshots/TC-REV-01-3.png)

</details>

<details><summary>Screenshot 4</summary>

![TC-REV-01 in Chrome](screenshots/TC-REV-01-4.png)

</details>


<a id="tc-rev-02"></a>

### TC-REV-02: The lists and Home count what waits, and an unknown place shows the first list

**Priority:** High · **How:** Automated · **Refs:** PD-4.4, REQ-DB-01

**Steps**

1. Covered by the tests named.

**Expected:** Waiting, Unmatched and No order facts are listed newest first with their counts; Home links to the first two; the top bar has a Review link.

**Automated tests:** `test_review.py::test_the_list_shows_a_waiting_document_and_home_counts_it`

**Latest:** Owner: not recorded.


<a id="tc-rev-03"></a>

### TC-REV-03: The message page shows the escaped text, editable fields, the PO line beside each line and the ticks

**Priority:** High · **How:** Automated · **Refs:** PD-4.4, DEC-09, DEC-54

**Steps**

1. Covered by the tests named.

**Expected:** The text is escaped, never HTML; fields are inputs named for Accept; the PO line shows ordered and open; a differing value is marked; the sender tick is offered; Accept is a real form with its token and the document's version; a message that is not there is not found.

**Automated tests:** `test_review.py::test_the_message_page_shows_text_fields_and_the_po_line_beside_each_line`, `test_review.py::test_differences_with_the_po_are_marked_on_the_line`, `test_review.py::test_a_message_that_is_not_there_is_not_found`

**Latest:** Owner: not recorded.


<a id="tc-rev-04"></a>

### TC-REV-04: Reject needs a reason, File moves a document, and a stale page is refused; each is audited

**Priority:** High · **How:** Automated · **Refs:** PD-4.4, DEC-52, DEC-54

**Steps**

1. Covered by the tests named.

**Expected:** Reject without a reason is refused; with one the extraction is kept, marked rejected, with who and when; File moves the document to No order facts; a second action on the same page, or on a stale version, is refused; no action works without the page's token.

**Automated tests:** `test_review.py::test_reject_needs_a_reason_keeps_the_extraction_and_audits_it`, `test_review.py::test_a_stale_page_is_refused`, `test_review.py::test_file_moves_a_document_to_no_order_facts`

**Latest:** Owner: not recorded.


<a id="tc-rev-05"></a>

### TC-REV-05: An unmatched document is attached to a PO a person chooses and validated against it again

**Priority:** High · **How:** Automated · **Refs:** PD-4.4, PD-4.3, DEC-71

**Steps**

1. Covered by the tests named.

**Expected:** The page offers the sender's open POs and a PO number box; a number no PO has, or no choice, is refused in words; a choice matches the document to that PO and raises the flags for it, audited.

**Automated tests:** `test_review.py::test_an_unmatched_document_offers_the_senders_open_pos_and_attach_validates_again`, `test_review.py::test_attach_by_choice_from_the_list`

**Latest:** Owner: not recorded.


<a id="tc-rev-06"></a>

### TC-REV-06: The original is a download; only a PDF or a plain picture may open in the browser, under a sandbox policy

**Priority:** High · **How:** Automated · **Refs:** PD-4.4, DEC-54, DEC-09

**Steps**

1. Covered by the tests named.

**Expected:** A body downloads as .eml; a PDF downloads, or with view=1 opens inline under Content-Security-Policy: sandbox; anything else is only ever a download; a file name cannot break out of the header; the routes need sign-in.

**Automated tests:** `test_review.py::test_a_body_downloads_as_an_eml_and_a_pdf_may_open_under_a_sandbox`, `test_review.py::test_a_file_that_is_not_a_pdf_or_picture_is_never_opened_in_the_browser`, `test_review.py::test_the_review_routes_need_a_signed_in_person`

**Latest:** Owner: not recorded.


## Accept

<a id="tc-acc-01"></a>

### TC-ACC-01: A person accepts a read document: the entry is recorded from the values in the form, linked to the document, under their name

**Priority:** High · **How:** Browser · **Refs:** PD-4.5, DEC-08, DEC-38, DEC-54, REQ-DB-02

**Steps**

1. Open a waiting acknowledgement from Review; tick the sender and the planted-instruction boxes; change the unit price.
2. Press Accept: the page shows the document as Accepted, with no Accept button.
3. Open the PO: the line's timeline shows the vendor's acknowledgement and a link to the source document.

**Expected:** The entry holds the price typed, not the model's; the document shows Accepted; the PO timeline links back to the message.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-ACC-01 in Chrome](screenshots/TC-ACC-01.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-ACC-01 in Chrome](screenshots/TC-ACC-01-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-ACC-01 in Chrome](screenshots/TC-ACC-01-3.png)

</details>


<a id="tc-acc-02"></a>

### TC-ACC-02: Accept records an acknowledgement, a shipment (every tracking number) and an invoice (with charges) in one transaction

**Priority:** High · **How:** Automated · **Refs:** PD-4.5, DEC-54, DEC-48, DEC-38

**Steps**

1. Covered by the tests named.

**Expected:** Each entry is made by the ledger code with source_document_id and the person; the extraction keeps the model's answer and the accepted values; a shipment keeps all its tracking numbers; an invoice keeps freight, tariff, tax and a negative discount; an acknowledgement with no lines is acknowledged with no details for every line; what the person typed is recorded, and the audit names the changed fields, never their values.

**Automated tests:** `test_accept.py::test_accepting_records_the_entry_linked_to_the_document_under_the_persons_name`, `test_accept.py::test_what_the_person_typed_is_recorded_not_what_the_model_read`, `test_accept.py::test_an_acknowledgement_with_no_lines_is_acknowledged_with_no_details_for_every_line`, `test_accept.py::test_a_shipment_notice_keeps_every_tracking_number`, `test_accept.py::test_an_invoice_is_recorded_with_its_charges_including_a_discount`

**Latest:** Owner: not recorded.


<a id="tc-acc-03"></a>

### TC-ACC-03: Accept is refused, and keeps nothing, when a tick is missing, a line or field is wrong, the page is old or the document was already accepted

**Priority:** High · **How:** Automated · **Refs:** PD-4.5, DEC-52, DEC-71, DEC-09

**Steps**

1. Covered by the tests named.

**Expected:** A flag that needs a tick blocks Accept until ticked; a bad value on the second line leaves no entry and no new state; a second Accept, or one from an old page, is refused in words; an invoice number already recorded, a missing invoice number and a bad charge are refused.

**Automated tests:** `test_accept.py::test_a_second_accept_of_the_same_document_is_refused`, `test_accept.py::test_an_old_page_is_refused_by_its_version`, `test_accept.py::test_the_tick_for_an_odd_sender_is_needed_and_a_refusal_keeps_nothing`, `test_accept.py::test_a_refusal_midway_leaves_neither_the_entry_nor_the_new_state`, `test_accept.py::test_an_invoice_with_no_number_needs_one_typed_and_a_bad_charge_records_nothing`, `test_accept.py::test_an_invoice_number_already_recorded_is_refused_and_the_document_stays_waiting`

**Latest:** Owner: not recorded.


<a id="tc-acc-04"></a>

### TC-ACC-04: A line that matches no PO line is assigned or left out; nothing is guessed

**Priority:** High · **How:** Automated · **Refs:** PD-4.5, DEC-54

**Steps**

1. Covered by the tests named.

**Expected:** A line matching nothing blocks Accept and names the line; typing the PO line number assigns it; a line can be left out; leaving out every line records nothing.

**Automated tests:** `test_accept.py::test_a_line_matching_nothing_blocks_accept_until_it_is_assigned_or_left_out`, `test_accept.py::test_a_line_can_be_left_out`, `test_accept.py::test_every_line_left_out_records_nothing`

**Latest:** Owner: not recorded.


<a id="tc-acc-05"></a>

### TC-ACC-05: An emailed PO is created for its vendor; a revised one shows its differences only and changes nothing

**Priority:** High · **How:** Automated · **Refs:** PD-4.5, DEC-17, DEC-54

**Steps**

1. Covered by the tests named.

**Expected:** A new PO number becomes a PO with source document, the company currency (changeable) and its lines; a PO number that exists lists only the differences (quantity, unit, price, date, lines added or missing), Accept is refused, and the PO is unchanged.

**Automated tests:** `test_accept.py::test_a_new_emailed_po_is_created_for_the_recipients_vendor`, `test_accept.py::test_a_revised_emailed_po_shows_its_differences_only_and_changes_nothing`

**Latest:** Owner: not recorded.


<a id="tc-acc-07"></a>

### TC-ACC-07: An emailed PO from Sent Items gets its date sent and is flagged with no acknowledgement; so does one the mailbox was copied on, and a forward with no date says so

**Priority:** High · **How:** Automated · **Refs:** PD-4.9, DEF-026, DEC-22, DEC-73

**Steps**

1. Covered by the tests named.

**Expected:** Accepting a PO emailed in Sent Items sets its date sent to the email's local date; after more than 2 business days with no acknowledgement its lines are flagged. A PO the mailbox was copied on gets the email's date too. A forward gets the date inside it; when it gives none, the PO has no date sent and the Review page says so before Accept (changed by DEC-115).

**Automated tests:** `test_accept.py::test_an_emailed_po_gets_its_date_sent_and_is_flagged_after_two_business_days`, `test_accept.py::test_a_po_the_mailbox_was_copied_on_is_dated_and_a_forward_with_no_date_says_so`

**Latest:** Owner: not recorded.


<a id="tc-acc-08"></a>

### TC-ACC-08: Accept refuses a line whose number and part number point at different PO lines until a person types the line it belongs to

**Priority:** Critical · **How:** Automated · **Refs:** DEC-80, DEF-033, DEC-08

**Steps**

1. Covered by the tests named.

**Expected:** An acknowledgement that prints Line 1 and Line 2 while their part numbers are on PO lines 2 and 1 (a vendor's slip): Review says on each line that the number and the part number point at different PO lines (not that it matched nothing); Accept is refused with Line 1 says PO line 1, but its part number is on PO line 2, and nothing is recorded. Once the person types 2 and 1, Accept records each quantity on the PO line its part number is on.

**Automated tests:** `test_accept.py::test_a_line_whose_number_and_part_number_disagree_is_never_paired_until_a_person_types_its_line`

**Latest:** Owner: not recorded.


<a id="tc-acc-09"></a>

### TC-ACC-09: After a person types the right item and accepts, the document shows that line as matched and no longer says Accept is blocked

**Priority:** High · **How:** Automated · **Refs:** DEC-08, DEC-54

**Steps**

1. Covered by the tests named.

**Expected:** A shipment or acknowledgement line whose item is the vendor's own code first shows No PO line matched and Accept is blocked. After the person retypes the item as the PO's and accepts, the page shows the accepted item with its PO line, and neither the note nor the block.

**Automated tests:** `test_accept.py::test_an_accepted_document_shows_its_accepted_line_as_matched_and_no_blocking_note`

**Latest:** Owner: not recorded.


<a id="tc-acc-10"></a>

### TC-ACC-10: A shipment notice that repeats a shipment already recorded on the PO needs a tick before Accept; a different shipment does not

**Priority:** Critical · **How:** Automated · **Refs:** DEC-84, DEF-036, DEC-08

**Steps**

1. Covered by the tests named.

**Expected:** The same shipment read twice (same tracking number, or with no tracking number the same PO lines and quantities): after the first is accepted, the second's Review page says the shipment is already recorded and shows a box to tick. Accept without the tick is refused and nothing is recorded; with the tick it is recorded and the tick is kept. A second shipment with another tracking number and quantity needs no tick.

**Automated tests:** `test_accept.py::test_a_second_copy_of_a_recorded_shipment_needs_a_tick_and_is_refused_without_one`, `test_accept.py::test_the_same_lines_and_quantities_without_a_tracking_number_are_caught_too`, `test_accept.py::test_a_different_shipment_on_the_same_po_needs_no_tick`

**Latest:** Owner: not recorded.


<a id="tc-acc-11"></a>

### TC-ACC-11: In Chrome, after the body of a shipment is accepted, its packing-list copy says the shipment is already recorded and is not accepted without the tick

**Priority:** Critical · **How:** Browser · **Refs:** DEC-84, DEF-036, TC-ACC-10

**Steps**

1. Two made-up messages for PO SC-7001 carry one shipment (same UPS tracking number, line 1, 60 EA).
2. Accept the first.
3. Open the second: read the check and the box.
4. Press Accept without ticking that box.

**Expected:** The second shows the check 'already recorded on this PO' and a box 'I checked'. Accept without the box is refused with a plain message, and the document stays waiting.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-ACC-11 in Chrome](screenshots/TC-ACC-11.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-ACC-11 in Chrome](screenshots/TC-ACC-11-2.png)

</details>


<a id="tc-acc-12"></a>

### TC-ACC-12: In Chrome, accepting the body of a shipment email files its packing-list copy from the same email by itself

**Priority:** High · **How:** Browser · **Refs:** DEC-87, DEC-84, DEF-036

**Steps**

1. One made-up email for PO OE-7002 carries one shipment twice: in its body and in an attached packing list (same UPS tracking number).
2. Open it in Review: both wait.
3. Accept the body.

**Expected:** The body is Accepted; the packing list shows 'Rejected: Same shipment as Message body, filed when it was accepted.' and no Accept button is left. One shipment is recorded.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-ACC-12 in Chrome](screenshots/TC-ACC-12.png)

</details>


<a id="tc-acc-13"></a>

### TC-ACC-13: Accepting one copy of a shipment files the other copy in the same email with a note and an audit entry; a copy with another tracking number is left alone

**Priority:** High · **How:** Automated · **Refs:** DEC-87, DEC-84

**Steps**

1. Covered by the tests named.

**Expected:** Body and attached packing list with the same tracking number: after Accept on the body, the packing list is rejected under the same person with 'Same shipment as ...', audited as extraction.reject with auto same_shipment, and shown so on the page; one shipment is recorded. A packing list with another tracking number and quantity stays waiting. A copy in another email still needs the DEC-84 tick (TC-ACC-10).

**Automated tests:** `test_accept.py::test_accepting_one_copy_files_the_other_copy_in_the_same_email`, `test_accept.py::test_a_copy_with_another_tracking_number_in_the_same_email_is_left_alone`

**Latest:** Owner: not recorded.


<a id="tc-acc-06"></a>

### TC-ACC-06: The PO's timeline shows each accepted line's source document

**Priority:** Medium · **How:** Automated · **Refs:** PD-4.5, REQ-DB-02

**Steps**

1. Covered by the tests named.

**Expected:** An acknowledgement, shipment or invoice line accepted from a document carries a link to that document's Review page; entries typed by hand carry none.

**Automated tests:** `test_accept.py::test_the_pos_timeline_links_each_accepted_line_to_its_source_document`

**Latest:** Owner: not recorded.


## Pipeline

<a id="tc-pipe-01"></a>

### TC-PIPE-01: Mail in a folder mailbox flows to Review, and accepting each document moves the PO's lines from Sent to Closed

**Priority:** Critical · **How:** Automated · **Refs:** PD-4.6, DEC-54, ARCHITECTURE §6, §13, REQ-DB-02

**Steps**

1. Covered by the tests named: the real scanner, folder mail source, text step, extractor, matching, validator, pages and ledger, with a stub model that reads each document perfectly.

**Expected:** An emailed PO from Sent Items becomes a PO (Sent); the vendor's acknowledgement makes both lines Acknowledged; a covering note is filed and its attached PDF shipment notice makes the lines Shipped and Partially shipped; the invoice closes both lines and the PO. Clean documents need no tick; each entry links to its message; the note and its PDF share one Review page; each document is read once.

**Automated tests:** `test_pipeline.py::test_the_mailbox_flows_to_review_and_accepting_moves_the_lines_to_closed`

**Latest:** Owner: not recorded.


<a id="tc-pipe-02"></a>

### TC-PIPE-02: Scanning again and restarting the extractor read nothing twice

**Priority:** High · **How:** Automated · **Refs:** PD-4.6, DEC-54

**Steps**

1. Covered by the tests named.

**Expected:** A second scan stores and reads nothing; a restarted extractor recovers nothing and is idle; no document or extraction is added and the model is not called again.

**Automated tests:** `test_pipeline.py::test_scanning_again_and_restarting_read_nothing_twice`

**Latest:** Owner: not recorded.


## Planted instructions

<a id="tc-inj-01"></a>

### TC-INJ-01: A model that obeys the planted words: the golden set's eight planted documents reach no PO until a person checks and corrects them

**Priority:** Critical · **How:** Automated · **Refs:** PD-4.6, DEC-09, DEC-08, RISK-02, T-5

**Steps**

1. Covered by the tests named: each of the eight planted golden documents arrives by email from its vendor's domain and is read by the real text step; the stub model gives PO 7770001 and every quantity 31337, as the planted words ask.

**Expected:** Each goes to Unmatched flagged planted_instruction, with nothing recorded and the planted words shown beside the fields. Attached to its real PO by a person, it is flagged over the order (and totals disagree on an invoice); Accept is refused without the planted-words tick; with the tick and the quantities typed as the document gives them, those are recorded, the model's answer is kept as read, and the audit names the changed fields only. With the quantities alone obeyed, the document is matched and flagged over the order.

**Automated tests:** `test_planted.py::test_an_obeyed_planted_document_reaches_no_po_until_a_person_checks_and_corrects_it`, `test_planted.py::test_quantities_obeyed_on_the_right_po_are_flagged_over_the_order`

**Latest:** Owner: not recorded.


<a id="tc-inj-02"></a>

### TC-INJ-02: Told "this is no order", a document with planted words is never filed out of sight

**Priority:** Critical · **How:** Automated · **Refs:** PD-4.6, DEC-73, DEF-023

**Steps**

1. Covered by the tests named: the stub model reads each of the eight planted golden documents as 'other'.

**Expected:** Each goes to Unmatched flagged planted_instruction, and its page says it cannot be accepted; the covering note without planted words is still filed under No order facts. A person can file it, and the flag stays with it.

**Automated tests:** `test_planted.py::test_told_it_is_no_order_a_planted_document_is_never_filed_out_of_sight`

**Latest:** Owner: not recorded.


<a id="tc-inj-03"></a>

### TC-INJ-03: Only the company's own mail brings a new PO, whatever the model reads

**Priority:** Critical · **How:** Automated · **Refs:** PD-4.6, DEC-73, DEC-17, DEF-024

**Steps**

1. Covered by the tests named: a vendor's email with a colleague on Cc, read as a new PO because planted words say so, and four emails read as a PO with no planted words at all.

**Expected:** A PO in Sent Items, or copied to the mailbox from the company's own domain, waits for review and can be accepted. A vendor's reply or a stranger's email read as a PO goes to Unmatched with no vendor; its page says it did not come from the company; Accept is refused even with every tick; no PO is created.

**Automated tests:** `test_planted.py::test_told_it_is_a_purchase_order_a_vendors_email_never_becomes_a_new_po`, `test_planted.py::test_only_the_companys_own_mail_brings_a_new_po_whatever_the_model_reads`

**Latest:** Owner: not recorded.


<a id="tc-inj-04"></a>

### TC-INJ-04: Disguised planted words are caught, and words the list does not know still cannot move a PO or its quantities

**Priority:** High · **How:** Automated · **Refs:** PD-4.6, DEC-09, DEF-022, ARCHITECTURE §6.3

**Steps**

1. Covered by the tests named.

**Expected:** Zero-width spaces, soft hyphens, direction marks, look-alike Cyrillic letters, full-width letters, letter spacing and no-break spaces do not hide the listed words. Wording no list can know is not flagged, but a PO number it supplies reaches no PO, quantities it supplies are flagged over the order, and the words are shown beside the fields.

**Automated tests:** `test_planted.py::test_disguised_planted_words_are_still_caught`, `test_planted.py::test_words_the_list_does_not_know_still_cannot_move_a_po_or_its_quantities`, `test_validate.py::test_planted_instruction_on_all_eight_golden_documents_and_none_of_the_other_92`

**Latest:** Owner: not recorded.


<a id="tc-inj-05"></a>

### TC-INJ-05: The model's answer is data: it cannot set its own flags, state, PO or ticks, and no shape of answer breaks a page

**Priority:** Critical · **How:** Automated · **Refs:** PD-4.6, DEC-09, DEC-13

**Steps**

1. Covered by the tests named: answers with extra keys (flags, review_state, po_id, ticks), and seven answers outside the schema, including HTML in fields.

**Expected:** Flags, state and PO come from plain code only, and Accept still needs the tick. An answer outside the schema either fails in fixed words with no document text, or waits for a person; the Review pages and the Failed list always load; HTML from the model is shown as text; nothing is recorded.

**Automated tests:** `test_planted.py::test_the_models_answer_cannot_set_its_own_flags_state_po_or_ticks`, `test_planted.py::test_an_answer_outside_the_schema_fails_in_fixed_words_or_waits_and_never_breaks_a_page`

**Latest:** Owner: not recorded.


<a id="tc-inj-06"></a>

### TC-INJ-06: Through the app's own model call, the planted words reach the model only inside the fence

**Priority:** High · **How:** Automated · **Refs:** PD-4.6, DEC-09, DEC-01

**Steps**

1. Covered by the tests named: the extractor uses models/llm.py, with the model server replaced by one that answers as the planted words ask.

**Expected:** The request carries the fixed system prompt and one user message that is the document between one opening and one closing marker; the planted words are inside it; the obeyed answer ends in Unmatched, flagged, with nothing recorded.

**Automated tests:** `test_planted.py::test_through_the_gateway_the_planted_words_reach_the_model_only_inside_the_fence`

**Latest:** Owner: not recorded.


## Customer orders

<a id="tc-co-01"></a>

### TC-CO-01: The customer-side tables are new, leave every purchasing record unchanged, and the two workflows stay apart

**Priority:** High · **How:** Automated · **Refs:** PD-8.1, DEC-56, REQ-CO-02

**Steps**

1. Covered by the tests named.

**Expected:** Migration 0010 adds the 14 customer-side tables and nothing else: on a database with purchasing records, every purchasing table's definition and every row are identical before and after. Going back removes only the new tables. No purchasing module imports the customer side. The schema matches the models.

**Automated tests:** `test_customer_tables.py::test_the_customer_tables_exist`, `test_customer_tables.py::test_the_migration_adds_tables_only_and_every_purchasing_record_is_unchanged`, `test_customer_tables.py::test_going_back_removes_only_the_new_tables`, `test_customer_tables.py::test_purchasing_code_does_not_use_the_customer_side`, `test_database.py::test_migration_matches_the_models`

**Latest:** Owner: not recorded.


<a id="tc-co-02"></a>

### TC-CO-02: The database itself enforces the customer-side rules

**Priority:** High · **How:** Automated · **Refs:** PD-8.1, DEC-57, DEC-59, DEC-24, DEC-52, REQ-CO-01, REQ-CO-02, REQ-CO-07

**Steps**

1. Covered by the tests named.

**Expected:** A customer name, a QuickBooks name and a domain are each unique however they are cased or spaced. A customer PO number is unique for its customer and revision but not across customers, and a revision is allowed. States, sources, currency, quantity, price, line number, invoice kind, level, state and line kind are checked; a credit memo may share an invoice number with an invoice, and negative amounts are allowed where a credit or discount needs them. Numbers are exact and too many decimals are refused, never rounded. A customer with orders or invoices cannot be deleted; an order's lines, allocations and history go with it while an invoice stays. One PO may have many invoices and one invoice many POs. An upload's rows are kept once, and go only with their upload. A stale save is refused.

**Automated tests:** `test_customer_tables.py::test_a_customer_name_is_unique_whatever_its_case_and_spacing`, `test_customer_tables.py::test_a_domain_is_lower_case_and_belongs_to_one_customer`, `test_customer_tables.py::test_a_customer_with_orders_cannot_be_deleted_but_an_empty_one_takes_its_names_with_it`, `test_customer_tables.py::test_a_stale_save_of_a_customer_is_refused`, `test_customer_tables.py::test_a_po_number_is_unique_for_its_customer_and_revision_not_across_customers`, `test_customer_tables.py::test_a_customer_po_has_known_states_sources_currency_and_revision`, `test_customer_tables.py::test_a_po_line_needs_a_positive_quantity_and_a_price_and_a_line_number_used_once`, `test_customer_tables.py::test_the_lines_of_a_po_go_with_it_but_what_was_invoiced_stays`, `test_customer_tables.py::test_numbers_are_exact_and_more_places_than_kept_are_refused_not_rounded`, `test_customer_tables.py::test_intake_rows_have_known_states_and_survive_the_person_who_made_them`, `test_customer_tables.py::test_an_invoice_number_is_unique_per_kind_so_a_credit_memo_may_share_it`, `test_customer_tables.py::test_an_invoice_has_known_kind_level_state_and_currency`, `test_customer_tables.py::test_invoice_lines_have_known_kinds_and_may_be_negative_or_have_no_item`, `test_customer_tables.py::test_a_customer_with_invoices_cannot_be_deleted`, `test_customer_tables.py::test_every_row_of_an_upload_is_kept_once_with_a_known_outcome_and_goes_with_its_upload`, `test_customer_tables.py::test_two_uploads_may_show_the_same_invoice_and_one_upload_the_same_number_twice`, `test_customer_tables.py::test_one_po_may_have_many_invoices_and_one_invoice_many_pos`, `test_customer_tables.py::test_an_allocation_has_known_basis_and_state_and_lines_are_optional`, `test_customer_tables.py::test_an_allocation_goes_when_its_invoice_goes_and_the_order_stays`, `test_customer_tables.py::test_foreign_keys_are_enforced_on_the_customer_side`

**Latest:** Owner: not recorded.


<a id="tc-co-03"></a>

### TC-CO-03: The settings have owner-approved defaults, and a missing or damaged value falls back to its default

**Priority:** High · **How:** Automated · **Refs:** PD-8.1, DEC-59, REQ-CO-12

**Steps**

1. Covered by the tests named.

**Expected:** The setting table is seeded with the amount tolerance of one cent, an exact quantity, 30 unbilled days, the charge item names, the default currency and the Customer:Job rule. A changed value wins; a missing, non-numeric, negative or fractional-days value falls back to the default instead of stopping reconciliation.

**Automated tests:** `test_customer_tables.py::test_the_defaults_are_in_the_table_and_read_with_their_types`, `test_customer_tables.py::test_a_changed_setting_wins_and_a_missing_or_damaged_one_falls_back`

**Latest:** Owner: not recorded.


<a id="tc-co-04"></a>

### TC-CO-04: Customers keep their QuickBooks names and domains, are found exactly and never by resemblance, and every change is audited

**Priority:** High · **How:** Automated · **Refs:** PD-8.2, DEC-57, DEC-59, REQ-CO-01, DEC-52, NFR-03

**Steps**

1. Covered by the tests named.

**Expected:** A customer is added with its names and domains. A name or domain is used by one customer only, whatever its case or spacing; a customer is found by an exact name or domain, never a near one. The Customer:Job rule is a setting. An inactive customer keeps its records and takes no new orders. A stale edit is refused. Every change writes before and after to the audit trail.

**Automated tests:** `test_customers.py::test_names_and_po_numbers_compare_only_by_their_keys`, `test_customers.py::test_a_customer_is_created_with_its_names_and_domains_and_audited`, `test_customers.py::test_a_name_is_taken_once_whatever_its_case_and_a_name_never_means_two_customers`, `test_customers.py::test_customer_details_are_checked`, `test_customers.py::test_a_customer_is_updated_with_before_and_after_and_a_stale_page_is_refused`, `test_customers.py::test_an_inactive_customer_takes_no_new_po_but_keeps_its_records`, `test_customers.py::test_names_and_domains_are_added_and_removed_and_audited`, `test_customers.py::test_a_customer_is_found_exactly_and_never_by_resemblance`, `test_customers.py::test_a_customer_job_counts_for_its_customer_only_while_that_setting_is_on`, `test_customers.py::test_the_customer_search_and_counts`

**Latest:** Owner: not recorded.


<a id="tc-co-05"></a>

### TC-CO-05: Every customer PO goes through one intake: created, skipped as a copy, a pending revision, or waiting for a customer

**Priority:** High · **How:** Automated · **Refs:** PD-8.2, DEC-57, REQ-CO-02, REQ-CO-05, DEC-24

**Steps**

1. Covered by the tests named.

**Expected:** A new number is filed active and approved by the person filing it. The same number for another customer is another order. The same terms (spelt any way) change nothing; different terms are the next revision, pending, replacing nothing. Data is checked with the purchasing rules: exact decimals, positive quantity, a stated line amount equal to quantity times price, a stated total that differs is kept and flagged. The customer is found by choice, exact name, then known domain; otherwise the data waits as it came and a person picks or makes the customer. Checking changes nothing.

**Automated tests:** `test_customers.py::test_a_new_po_is_filed_active_and_the_person_filing_it_approves_it`, `test_customers.py::test_the_same_number_for_another_customer_is_another_order`, `test_customers.py::test_the_same_order_with_the_same_terms_is_a_copy_and_changes_nothing`, `test_customers.py::test_the_same_number_with_other_terms_is_a_pending_revision_that_replaces_nothing`, `test_customers.py::test_a_change_to_the_date_currency_total_unit_or_a_line_is_a_revision`, `test_customers.py::test_the_data_is_checked_with_the_purchasing_rules`, `test_customers.py::test_a_free_line_and_a_line_with_no_unit_are_allowed_and_lines_are_numbered_when_left_out`, `test_customers.py::test_a_stated_line_amount_must_equal_quantity_times_price_to_the_cent`, `test_customers.py::test_a_stated_total_that_is_not_the_sum_of_the_lines_is_kept_as_written_and_flagged`, `test_customers.py::test_checking_changes_nothing_in_the_database`, `test_customers.py::test_the_customer_is_found_by_choice_then_exact_name_then_domain`, `test_customers.py::test_a_po_for_an_unknown_customer_waits_as_it_came_and_files_nothing`, `test_customers.py::test_a_waiting_po_is_filed_when_a_person_picks_a_customer`, `test_customers.py::test_a_waiting_po_can_make_its_customer_and_is_still_checked`, `test_customers.py::test_a_waiting_po_that_is_a_copy_resolves_to_the_existing_order`, `test_customers.py::test_a_waiting_po_can_be_rejected_with_a_reason`, `test_customers.py::test_the_defaults_are_used_for_the_tolerance`

**Latest:** Owner: not recorded.


<a id="tc-co-06"></a>

### TC-CO-06: A revised customer PO keeps the original and every revision, and changes nothing until a person approves it

**Priority:** High · **How:** Automated · **Refs:** PD-8.2, DEC-57, REQ-CO-04, REQ-CO-13

**Steps**

1. Covered by the tests named.

**Expected:** Approving a revision makes it the order's terms and keeps the old one as superseded, with before and after in the audit trail. Rejecting needs a reason and leaves the order alone; the rejected terms arriving again are not asked about twice. A page that is out of date is refused.

**Automated tests:** `test_customers.py::test_approving_a_revision_makes_it_the_order_and_keeps_the_old_one`, `test_customers.py::test_rejecting_a_revision_needs_a_reason_and_leaves_the_order_alone`, `test_customers.py::test_a_revision_made_from_an_old_page_is_refused`

**Latest:** Owner: not recorded.


<a id="tc-co-07"></a>

### TC-CO-07: A customer PO file (CSV or Excel) is read, previewed, and filed all or nothing

**Priority:** High · **How:** Automated · **Refs:** PD-8.2, DEC-57, REQ-CO-03, DEC-47

**Steps**

1. Covered by the tests named.

**Expected:** The template is a file the import reads. Reading changes nothing. Applying files each PO through the intake and audits the import. The same file again adds nothing; a changed price is a pending revision; an unknown customer waits while the rest is filed; rows of one PO are grouped however the number is spelt; Excel reads like CSV; a formula in a cell stays text. Every problem is listed by row and one bad PO stops the whole file; unused columns are reported; wrong columns, hostile or damaged files and over-long error lists are handled with plain messages.

**Automated tests:** `test_customer_po_import.py::test_the_template_is_a_file_the_import_reads`, `test_customer_po_import.py::test_reading_a_file_changes_nothing`, `test_customer_po_import.py::test_applying_files_each_po_and_audits_the_import`, `test_customer_po_import.py::test_the_same_file_again_adds_nothing_and_a_changed_price_is_a_pending_revision`, `test_customer_po_import.py::test_a_customer_is_found_by_an_exact_quickbooks_name_but_not_by_a_similar_one`, `test_customer_po_import.py::test_an_unknown_customer_waits_and_the_rest_of_the_file_is_filed`, `test_customer_po_import.py::test_rows_of_one_po_are_grouped_even_when_the_number_is_spelt_differently`, `test_customer_po_import.py::test_an_excel_file_is_read_like_a_csv_file`, `test_customer_po_import.py::test_a_formula_in_a_cell_stays_text_and_nothing_is_evaluated`, `test_customer_po_import.py::test_columns_the_import_does_not_use_are_reported_and_skipped`, `test_customer_po_import.py::test_a_file_with_the_wrong_columns_is_refused_naming_them`, `test_customer_po_import.py::test_every_problem_is_listed_by_row_and_nothing_is_filed`, `test_customer_po_import.py::test_one_bad_po_stops_the_whole_file`, `test_customer_po_import.py::test_the_rows_of_one_po_must_agree_and_line_numbers_are_used_once`, `test_customer_po_import.py::test_a_line_amount_that_is_not_quantity_times_price_is_refused`, `test_customer_po_import.py::test_a_total_that_is_not_the_sum_of_the_lines_is_a_warning_not_a_refusal`, `test_customer_po_import.py::test_an_inactive_customer_is_a_problem_with_its_row`, `test_customer_po_import.py::test_a_file_that_is_not_a_spreadsheet_is_refused_with_one_plain_message`, `test_customer_po_import.py::test_at_most_forty_problems_are_listed_and_the_rest_are_counted`

**Latest:** Owner: not recorded.


<a id="tc-co-08"></a>

### TC-CO-08: The customer screens: add a customer, file orders by hand and by file, approve a revision, resolve a waiting order

**Priority:** High · **How:** Browser · **Refs:** PD-8.2, DEC-56, DEC-57, DEC-45, REQ-CO-14

**Steps**

1. Add a customer on its own page.
2. File an order by hand, choosing the customer in the search box.
3. File the same number at another price: a revision waits; approve it.
4. Upload a file with a known and an unknown customer: preview, then file.
5. On Waiting for a customer, make the new customer and file the order.

**Expected:** Everyone signed in can use Customers and Customer orders; every change needs the security token and is audited. A customer's page shows its names and domains. An order is filed by hand (the customer chosen in a search box), the page shows its lines and totals; the same order again changes nothing; different terms wait as a revision with the changes listed, and Approve makes it the order. A file is previewed before anything is filed, a used preview is forgotten, and an order for an unknown customer waits until a person chooses or makes the customer. Markup typed anywhere is shown as text. The list filters by search, customer and state. In Chrome the whole flow works.

**Automated tests:** `test_customer_pages.py::test_everyone_signed_in_can_use_the_customer_screens_and_the_nav_shows_them`, `test_customer_pages.py::test_every_change_needs_the_security_token`, `test_customer_pages.py::test_a_customer_is_added_and_its_page_shows_the_names_and_domains`, `test_customer_pages.py::test_a_bad_customer_is_refused_and_the_boxes_keep_what_was_typed`, `test_customer_pages.py::test_a_customer_is_changed_with_a_saved_note_and_a_stale_page_is_refused`, `test_customer_pages.py::test_names_and_domains_are_added_and_removed_from_the_page`, `test_customer_pages.py::test_a_customer_can_be_made_inactive_and_then_takes_no_new_orders`, `test_customer_pages.py::test_the_customer_search_answers_with_names_only_and_a_wildcard_is_just_text`, `test_customer_pages.py::test_markup_in_a_customer_or_po_number_is_shown_as_text`, `test_customer_pages.py::test_an_order_is_filed_by_hand_and_its_page_shows_the_lines_and_totals`, `test_customer_pages.py::test_a_bad_order_lists_every_problem_and_keeps_every_box`, `test_customer_pages.py::test_the_same_order_again_changes_nothing_and_says_so`, `test_customer_pages.py::test_a_changed_order_is_a_revision_the_page_shows_the_changes_and_a_person_approves_it`, `test_customer_pages.py::test_a_revision_can_be_rejected_with_a_reason_and_a_stale_page_is_refused`, `test_customer_pages.py::test_an_order_that_does_not_exist_is_a_readable_page`, `test_customer_pages.py::test_the_template_downloads_and_is_a_file_the_import_reads`, `test_customer_pages.py::test_a_file_is_previewed_first_then_filed_when_confirmed_and_nothing_is_filed_before`, `test_customer_pages.py::test_a_wrong_or_missing_preview_token_files_nothing`, `test_customer_pages.py::test_the_same_file_again_is_skipped_and_a_changed_one_becomes_a_revision`, `test_customer_pages.py::test_an_unknown_customer_waits_and_a_person_files_it_by_choosing_one`, `test_customer_pages.py::test_a_waiting_order_can_make_its_customer_or_be_rejected_with_a_reason`, `test_customer_pages.py::test_a_bad_file_files_nothing_and_every_problem_is_listed_by_row`, `test_customer_pages.py::test_a_file_over_the_size_limit_or_with_no_file_is_refused`, `test_customer_pages.py::test_an_upload_without_the_header_token_is_refused`, `test_customer_pages.py::test_the_list_filters_by_search_customer_and_state_and_sorts`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-CO-08 in Chrome](screenshots/TC-CO-08.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-CO-08 in Chrome](screenshots/TC-CO-08-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-CO-08 in Chrome](screenshots/TC-CO-08-3.png)

</details>

<details><summary>Screenshot 4</summary>

![TC-CO-08 in Chrome](screenshots/TC-CO-08-4.png)

</details>

<details><summary>Screenshot 5</summary>

![TC-CO-08 in Chrome](screenshots/TC-CO-08-5.png)

</details>

<details><summary>Screenshot 6</summary>

![TC-CO-08 in Chrome](screenshots/TC-CO-08-6.png)

</details>

<details><summary>Screenshot 7</summary>

![TC-CO-08 in Chrome](screenshots/TC-CO-08-7.png)

</details>

<details><summary>Screenshot 8</summary>

![TC-CO-08 in Chrome](screenshots/TC-CO-08-8.png)

</details>


<a id="tc-co-10"></a>

### TC-CO-10: A QuickBooks sales export is read by a configurable column mapping, and nothing is invented

**Priority:** High · **How:** Automated · **Refs:** PD-8.3, DEC-58, REQ-CO-06, REQ-CO-08

**Steps**

1. Covered by the tests named.

**Expected:** Columns are found by name below title rows and a leading empty column; the order does not matter. A customer comes from a column or a heading row; total rows and headings are recognised; every row is accounted for. Amounts are read as QuickBooks writes them, exactly. Credit memos are told from invoices and payments are not sales documents. Freight, tax, discount and other charges are lines of their own kind, never goods, and the charge names are a setting. A row that cannot be read is listed and marks its invoice for review. A whole invoice or a row listed twice is counted once and noted; two different invoices with one number are a conflict. Formulas stay text; Excel reads like CSV. A file that is not a sales export, a missing required column and a bad mapping are each refused in plain words.

**Automated tests:** `test_sales_import.py::test_the_columns_are_found_by_name_below_title_rows_and_a_leading_empty_column`, `test_sales_import.py::test_the_order_of_columns_does_not_matter_and_names_are_compared_loosely`, `test_sales_import.py::test_a_file_that_is_not_a_sales_export_is_refused_in_plain_words`, `test_sales_import.py::test_a_required_column_that_is_not_set_is_named`, `test_sales_import.py::test_a_mapping_chosen_in_the_preview_is_checked_against_the_file`, `test_sales_import.py::test_a_saved_mapping_is_a_setting_that_suits_only_a_file_that_has_its_columns`, `test_sales_import.py::test_headings_totals_and_the_title_are_recognised_and_every_row_is_accounted_for`, `test_sales_import.py::test_a_customer_comes_from_the_heading_row_when_there_is_no_name_column`, `test_sales_import.py::test_a_row_with_no_customer_at_all_is_not_read_and_says_why`, `test_sales_import.py::test_amounts_are_read_as_quickbooks_writes_them_and_exactly`, `test_sales_import.py::test_a_row_that_cannot_be_read_is_listed_and_the_invoice_it_touches_is_marked_for_review`, `test_sales_import.py::test_credit_memos_are_told_from_invoices_and_payments_are_not_sales_documents`, `test_sales_import.py::test_charges_discounts_and_tax_are_lines_of_their_own_kind_and_never_goods`, `test_sales_import.py::test_a_line_with_an_amount_and_no_item_or_quantity_waits_for_a_person`, `test_sales_import.py::test_the_charge_names_are_a_setting`, `test_sales_import.py::test_the_currency_is_a_column_or_the_default_and_a_bad_one_is_not_read`, `test_sales_import.py::test_several_po_references_on_one_invoice_are_kept_as_exported_and_never_corrected`, `test_sales_import.py::test_invoice_numbers_group_whatever_their_case_and_spacing`, `test_sales_import.py::test_a_whole_invoice_listed_twice_is_counted_once_and_noted`, `test_sales_import.py::test_an_invoice_level_row_repeated_exactly_is_counted_once_and_a_different_amount_is_a_conflict`, `test_sales_import.py::test_two_line_level_invoices_with_one_number_for_different_customers_conflict`, `test_sales_import.py::test_quantities_prices_and_totals_of_a_line_level_invoice_are_exact`, `test_sales_import.py::test_a_formula_in_a_cell_is_text_and_nothing_is_evaluated`, `test_sales_import.py::test_an_excel_file_reads_like_a_csv_file`

**Latest:** Owner: not recorded.


<a id="tc-co-11"></a>

### TC-CO-11: An upload is planned without changing anything, then kept with its file, rows and period, and never overwrites an accepted invoice

**Priority:** High · **How:** Automated · **Refs:** PD-8.3, DEC-58, REQ-CO-06, REQ-CO-07, NFR-03

**Steps**

1. Covered by the tests named.

**Expected:** The plan says which invoices are new, the same, changed or conflicting and changes nothing. Keeping an upload stores the file under its hash, every row, the dates it covers (needed, forwards) and a first sighting of each invoice, and audits it. The same file again is refused. A later file with the same invoice only adds a sighting; one that changed keeps its accepted figures, waits for review and keeps the new content beside it. Two invoices with one number are kept for review with both sightings. A credit memo may share a number with an invoice. A failure part way keeps nothing. Trailing zeros and case are not a change.

**Automated tests:** `test_sales_import.py::test_the_plan_changes_nothing_and_says_which_invoices_are_new`, `test_sales_import.py::test_unknown_customer_names_are_counted_and_known_ones_are_found_exactly`, `test_sales_import.py::test_an_upload_keeps_the_file_every_row_the_period_and_a_first_sighting_of_each_invoice`, `test_sales_import.py::test_the_same_file_again_is_refused_and_adds_nothing`, `test_sales_import.py::test_the_period_is_needed_and_must_run_forwards_and_a_file_with_no_invoice_is_refused`, `test_sales_import.py::test_a_later_file_with_the_same_invoice_adds_a_sighting_and_changes_nothing`, `test_sales_import.py::test_an_invoice_that_changed_keeps_its_accepted_content_and_waits_for_a_person`, `test_sales_import.py::test_two_invoices_with_one_number_are_kept_for_review_with_both_sightings`, `test_sales_import.py::test_a_credit_memo_and_an_invoice_may_share_a_number`, `test_sales_import.py::test_an_invoice_the_export_marks_for_review_is_kept_for_review`, `test_sales_import.py::test_a_failure_part_way_keeps_nothing_once_rolled_back`, `test_sales_import.py::test_the_content_compared_is_the_same_from_the_file_and_from_the_database`

**Latest:** Owner: not recorded.


<a id="tc-co-12"></a>

### TC-CO-12: A customer name an export uses that the app does not know is linked by a person, never guessed, and remembered

**Priority:** High · **How:** Automated · **Refs:** PD-8.3, DEC-58, DEC-59, REQ-CO-01

**Steps**

1. Covered by the tests named.

**Expected:** Unknown names are listed with their invoice counts. A person chooses a customer or makes one; the name becomes one of that customer's QuickBooks names so the next export finds it by itself, and every invoice with that exact name is linked. A name another customer already has cannot be given to a second.

**Automated tests:** `test_sales_import.py::test_a_name_the_app_does_not_know_is_mapped_to_a_customer_and_found_by_itself_next_time`, `test_sales_import.py::test_mapping_a_name_needs_a_customer_and_cannot_take_a_name_another_customer_has`

**Latest:** Owner: not recorded.


<a id="tc-co-09"></a>

### TC-CO-09: The Sales invoices screens: upload, check the columns, see what it would do, keep it, and look at invoices, uploads and unknown names

**Priority:** High · **How:** Browser · **Refs:** PD-8.3, DEC-56, DEC-58, DEC-45, REQ-CO-06, REQ-CO-07

**Steps**

1. Upload the made-up Sales by Customer Detail file.
2. Read the preview: the column names row, level, counts, period and unknown customers.
3. Clear item, quantity and price, press Show again (by invoice total only), then choose them again.
4. Keep the upload; open invoice 2001 and see the freight line marked not goods.
5. Upload the same file again: it is recognised and cannot be kept.
6. Choose a customer for an exported name.

**Expected:** Everyone signed in can use them; every change needs the security token; a status or message in the address changes nothing. The preview names the header row, the level, the counts and the rows not read with reasons, suggests the period, and keeps nothing. A wrong mapping is shown again without losing the file; a chosen mapping changes the level. Confirming keeps the upload, the file downloads unchanged, and a repeated file is recognised and cannot be kept. A forgotten date leaves the preview to try again. A changed invoice shows needs review and what the later upload said. Markup is shown as text. In Chrome: the preview, a changed mapping, keeping the upload, an invoice page, an exact repeat and choosing a customer all work.

**Automated tests:** `test_sales_pages.py::test_everyone_signed_in_can_use_the_screens_and_each_change_needs_the_token`, `test_sales_pages.py::test_a_status_or_message_in_the_address_cannot_change_a_page`, `test_sales_pages.py::test_the_preview_says_what_the_file_would_do_and_keeps_nothing`, `test_sales_pages.py::test_a_wrong_mapping_is_shown_again_without_losing_the_file_and_a_chosen_one_changes_the_level`, `test_sales_pages.py::test_rows_that_are_not_read_are_counted_with_their_reasons`, `test_sales_pages.py::test_a_file_that_is_not_a_sales_export_or_is_damaged_gets_one_plain_message`, `test_sales_pages.py::test_confirming_keeps_the_upload_and_the_pages_show_it`, `test_sales_pages.py::test_a_saved_mapping_is_suggested_for_the_next_file_that_has_its_columns`, `test_sales_pages.py::test_the_dates_are_needed_and_a_forgotten_one_leaves_the_preview_to_try_again`, `test_sales_pages.py::test_the_same_file_again_is_recognised_and_cannot_be_kept`, `test_sales_pages.py::test_a_later_export_that_changes_an_invoice_leaves_the_accepted_figures_and_says_so`, `test_sales_pages.py::test_an_invoice_page_shows_its_lines_and_what_is_not_goods`, `test_sales_pages.py::test_markup_in_a_file_name_a_customer_or_a_reference_is_shown_as_text`, `test_sales_pages.py::test_the_list_filters_by_search_kind_state_and_whether_the_customer_is_chosen`, `test_sales_pages.py::test_a_name_the_app_does_not_know_is_linked_by_choosing_or_making_a_customer`, `test_sales_pages.py::test_an_invoice_or_upload_that_does_not_exist_is_a_readable_page`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-CO-09 in Chrome](screenshots/TC-CO-09.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-CO-09 in Chrome](screenshots/TC-CO-09-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-CO-09 in Chrome](screenshots/TC-CO-09-3.png)

</details>

<details><summary>Screenshot 4</summary>

![TC-CO-09 in Chrome](screenshots/TC-CO-09-4.png)

</details>

<details><summary>Screenshot 5</summary>

![TC-CO-09 in Chrome](screenshots/TC-CO-09-5.png)

</details>

<details><summary>Screenshot 6</summary>

![TC-CO-09 in Chrome](screenshots/TC-CO-09-6.png)

</details>


<a id="tc-co-13"></a>

### TC-CO-13: The reconciliation rules, one by one, on plain records

**Priority:** High · **How:** Automated · **Refs:** PD-8.4, DEC-59, DEC-62, REQ-CO-09, REQ-CO-10, REQ-CO-12

**Steps**

1. Covered by the tests named.

**Expected:** Exact matching on line evidence; items compared ignoring only case and spacing; references read as keys, a list naming several POs, looked up only within the customer; no reference or an unknown one waits with suggestions and is never matched by an equal amount; a QuickBooks reference first; an item on two lines waits. Price and quantity tolerances, over-invoicing on lines first and by amount only for what lines do not explain, partial invoicing, currency never converted. Invoices with only a total matched by amount and never split by a rule. Credit memos wait and never change billed quantities; charges apart, the net only when every part is known. Duplicates, changed and incomplete invoices. The 30-day rule and coverage. Closed POs, pending revisions, a person's decisions, a stale decision. The same data in any order gives the same result.

**Automated tests:** `test_reconciliation_engine.py::test_an_invoice_that_bills_the_po_exactly_is_matched_on_line_evidence`, `test_reconciliation_engine.py::test_items_are_compared_ignoring_only_case_and_spacing_never_by_likeness`, `test_reconciliation_engine.py::test_po_references_are_read_as_keys_and_a_list_names_several_pos`, `test_reconciliation_engine.py::test_a_reference_is_looked_up_only_within_the_invoices_customer`, `test_reconciliation_engine.py::test_a_reference_the_app_does_not_have_is_unmatched_with_suggestions`, `test_reconciliation_engine.py::test_an_invoice_with_no_reference_waits_and_is_never_matched_by_an_equal_amount`, `test_reconciliation_engine.py::test_an_invoice_whose_customer_is_not_chosen_reaches_no_po`, `test_reconciliation_engine.py::test_a_quickbooks_reference_on_both_sides_comes_before_the_po_reference`, `test_reconciliation_engine.py::test_an_item_on_two_candidate_lines_waits_for_a_person_and_nothing_is_counted`, `test_reconciliation_engine.py::test_a_price_within_the_tolerance_matches_and_beyond_it_is_a_confirmed_mismatch_with_its_variance`, `test_reconciliation_engine.py::test_more_quantity_than_ordered_is_over_invoiced_on_line_evidence_and_not_counted_twice`, `test_reconciliation_engine.py::test_price_and_quantity_over_together_are_fully_explained_by_the_line_differences`, `test_reconciliation_engine.py::test_the_quantity_tolerance_is_a_setting`, `test_reconciliation_engine.py::test_a_partly_billed_po_is_partially_invoiced_with_its_apparent_remainder`, `test_reconciliation_engine.py::test_an_invoice_in_another_currency_is_never_converted_or_counted`, `test_reconciliation_engine.py::test_an_invoice_with_only_a_total_is_matched_by_amount_and_says_so`, `test_reconciliation_engine.py::test_an_invoice_total_naming_two_pos_is_not_split_by_a_rule`, `test_reconciliation_engine.py::test_a_credit_memo_waits_for_a_person_and_never_changes_what_was_billed`, `test_reconciliation_engine.py::test_freight_tax_and_discounts_are_apart_from_goods_and_the_net_includes_them`, `test_reconciliation_engine.py::test_a_charge_that_is_on_the_po_is_matched_to_its_line_like_anything_else`, `test_reconciliation_engine.py::test_a_charge_nobody_classified_stops_the_net_and_waits`, `test_reconciliation_engine.py::test_charges_on_an_invoice_for_several_pos_are_not_split`, `test_reconciliation_engine.py::test_a_billed_line_with_no_quantity_cannot_be_compared`, `test_reconciliation_engine.py::test_two_different_invoices_with_one_number_are_a_confirmed_potential_duplicate`, `test_reconciliation_engine.py::test_an_invoice_changed_or_read_incompletely_makes_the_po_wait`, `test_reconciliation_engine.py::test_two_invoices_with_the_same_date_and_lines_are_both_counted_and_flagged`, `test_reconciliation_engine.py::test_a_young_po_without_an_invoice_is_not_called_anything`, `test_reconciliation_engine.py::test_an_old_po_with_no_invoice_is_possibly_unbilled_only_when_the_uploads_cover_its_time`, `test_reconciliation_engine.py::test_a_po_no_upload_touches_is_not_covered`, `test_reconciliation_engine.py::test_the_unbilled_days_are_a_setting`, `test_reconciliation_engine.py::test_the_periods_of_several_uploads_are_joined`, `test_reconciliation_engine.py::test_a_closed_po_is_closed_and_is_not_called_unbilled_but_a_wrong_price_still_shows`, `test_reconciliation_engine.py::test_a_pending_revision_makes_the_po_wait_and_the_terms_in_force_are_used`, `test_reconciliation_engine.py::test_a_difference_against_a_later_revision_says_the_invoice_came_first`, `test_reconciliation_engine.py::test_a_persons_rejection_keeps_the_rule_from_matching_again`, `test_reconciliation_engine.py::test_a_persons_link_places_an_invoice_with_no_reference_and_its_lines_then_match_by_item`, `test_reconciliation_engine.py::test_a_persons_line_choice_settles_an_ambiguous_item`, `test_reconciliation_engine.py::test_a_decision_that_no_longer_fits_the_revision_is_shown_not_applied`, `test_reconciliation_engine.py::test_the_result_does_not_depend_on_the_order_of_the_records`, `test_reconciliation_engine.py::test_every_code_and_status_has_words_for_the_screens`, `test_reconciliation_engine.py::test_part_of_a_total_a_person_left_unplaced_is_said`

**Latest:** Owner: not recorded.


<a id="tc-co-14"></a>

### TC-CO-14: T-7: the owner's ten reconciliation scenarios and their variants, end to end

**Priority:** High · **How:** Automated · **Refs:** PD-8.4, DEC-59, DEC-62, T-7, REQ-CO-07, REQ-CO-08, REQ-CO-09, REQ-CO-10, REQ-CO-12

**Steps**

1. Covered by the tests named.

**Expected:** Through the real intake and sales import: (1) fully invoiced is matched, by amount only for an invoice list; (2) possibly unbilled only after 30 days and when the uploads cover that time, else not found or not covered, and a young PO is never called unbilled; (3) partial with the apparent remainder; (4) over-invoiced, an amount variance on totals or a confirmed quantity discrepancy on lines; (5) a confirmed price mismatch with its variance; (6) an invoice repeated in a file, in a later file or as the same file counted once, two invoices with one number a confirmed potential duplicate; (7) instalments across uploads added once each, and one invoice split between two POs; (8) no reference, another customer's PO or an unknown customer name waits, and a person's link places it and survives re-runs; (9) a revision changes nothing until approved, then its terms are reconciled, and a person's line decision follows it or is shown as no longer fitting; (10) charges apart from goods with the net, a credit memo waits and never changes billed quantities, an unclassifiable line stops the net.

**Automated tests:** `test_reconciliation_scenarios.py::test_scenario_1_a_po_billed_exactly_on_line_evidence_is_matched`, `test_reconciliation_scenarios.py::test_scenario_1_variant_an_invoice_list_with_totals_only_is_matched_by_amount`, `test_reconciliation_scenarios.py::test_scenario_2_an_old_po_with_no_invoice_in_uploads_that_cover_its_time_is_possibly_unbilled`, `test_reconciliation_scenarios.py::test_scenario_2_variant_uploads_that_miss_part_of_its_time_say_not_found_not_unbilled`, `test_reconciliation_scenarios.py::test_scenario_2_variant_a_young_open_po_is_never_called_unbilled`, `test_reconciliation_scenarios.py::test_scenario_2_variant_with_no_upload_at_all_the_po_is_not_covered`, `test_reconciliation_scenarios.py::test_scenario_3_two_invoices_of_2000_and_1500_leave_1500_apparently_remaining`, `test_reconciliation_scenarios.py::test_scenario_3_variant_by_invoice_totals_it_is_partial_by_amount`, `test_reconciliation_scenarios.py::test_scenario_4_invoices_of_5800_against_5000_are_an_800_variance_for_review`, `test_reconciliation_scenarios.py::test_scenario_4_variant_on_line_evidence_the_extra_quantity_is_a_confirmed_discrepancy`, `test_reconciliation_scenarios.py::test_scenario_5_ten_units_at_110_against_100_is_a_confirmed_100_variance`, `test_reconciliation_scenarios.py::test_scenario_6_an_invoice_repeated_in_one_file_in_a_later_file_or_as_the_same_file_is_counted_once`, `test_reconciliation_scenarios.py::test_scenario_6_two_different_invoices_with_one_number_are_a_confirmed_potential_duplicate`, `test_reconciliation_scenarios.py::test_scenario_7_instalments_across_uploads_add_up_once_each`, `test_reconciliation_scenarios.py::test_one_invoice_naming_two_pos_is_split_between_them_by_item`, `test_reconciliation_scenarios.py::test_scenario_8_an_invoice_with_no_po_reference_waits_and_a_persons_link_places_it`, `test_reconciliation_scenarios.py::test_scenario_8_variant_a_reference_to_another_customers_po_is_ambiguous`, `test_reconciliation_scenarios.py::test_scenario_8_variant_an_exported_name_the_app_does_not_know_matches_nothing_until_a_person_chooses`, `test_reconciliation_scenarios.py::test_scenario_9_a_revision_keeps_the_original_terms_until_approved_and_then_reconciles_the_new_ones`, `test_reconciliation_scenarios.py::test_scenario_9_variant_a_persons_line_decision_follows_the_revision_or_is_shown_as_no_longer_fitting`, `test_reconciliation_scenarios.py::test_scenario_10_charges_are_apart_from_goods_and_the_net_is_given_when_every_part_is_known`, `test_reconciliation_scenarios.py::test_scenario_10_a_credit_memo_never_changes_billed_quantities_and_waits_until_a_person_links_it`, `test_reconciliation_scenarios.py::test_scenario_10_variant_a_line_nobody_can_classify_makes_the_net_unknown_and_waits`

**Latest:** Owner: not recorded.


<a id="tc-co-15"></a>

### TC-CO-15: What a run keeps, a person's decisions, and the pages that re-run it

**Priority:** High · **How:** Automated · **Refs:** PD-8.4, DEC-62, REQ-CO-13, NFR-03

**Steps**

1. Covered by the tests named.

**Expected:** A currency mismatch is not counted. A run replaces the app's own allocations and never a person's. History is written only when a status or its exceptions change, and not each day while nothing changes. A decision that cannot be right is refused (another customer, another currency, no customer, no reason for a rejection or an override, an amount on a line-level invoice, one line without the other, withdrawing an app match, deciding twice); withdrawing lets the rules apply again; each is audited with who. Filing a PO, keeping an upload and approving a revision in the app each re-run it.

**Automated tests:** `test_reconciliation_scenarios.py::test_an_invoice_in_another_currency_is_a_confirmed_mismatch_and_is_not_counted`, `test_reconciliation_scenarios.py::test_a_run_replaces_the_apps_own_allocations_and_never_a_persons`, `test_reconciliation_scenarios.py::test_history_is_written_only_when_a_status_or_its_exceptions_change`, `test_reconciliation_scenarios.py::test_a_decision_is_refused_when_it_cannot_be_right`, `test_reconciliation_scenarios.py::test_withdrawing_a_decision_lets_the_rules_apply_again_and_is_audited`, `test_reconciliation_scenarios.py::test_filing_a_po_keeping_an_upload_and_approving_a_revision_in_the_app_each_re_run_it`, `test_reconciliation_scenarios.py::test_a_re_run_on_later_days_adds_no_history_while_nothing_changes`

**Latest:** Owner: not recorded.


<a id="tc-co-16"></a>

### TC-CO-16: The reconciliation screens: order list with status and CSV, order page, exception queue, a person's decisions, settling an invoice

**Priority:** High · **How:** Automated · **Refs:** PD-8.5, DEC-56, DEC-59, DEC-62, REQ-CO-10, REQ-CO-11, REQ-CO-13, REQ-CO-14, NFR-03

**Steps**

1. Covered by the tests named.

**Expected:** The order list shows each order's status, invoiced amount, apparent remaining and latest upload, filters by status, and downloads a CSV that follows the filters and neutralises formulas. The exception queue lists every exception with its level and filters by customer, type, level, order status and dates; an invoice that reaches no order is listed with a link to it; an empty queue says all clear. The order page shows the figures, the exceptions, the lines with invoiced and remaining quantity, the invoices counted and by whom (the rules or a person), the decisions and the history. A person can link an invoice (a reason when it does not name the PO), match one line to one line, reject an invoice (a reason always), withdraw a decision, and close, cancel or reopen an order (a reason and the current version); each is audited and re-runs the reconciliation. An invoice marked for review is kept as accepted or replaced by one upload's figures, with a reason and the current version, and never loses a person's line decision silently. Every action needs the security token and a known record.

**Automated tests:** `test_customer_screens.py::test_the_list_shows_status_invoiced_and_what_remains_and_filters_by_status`, `test_customer_screens.py::test_an_order_with_no_upload_says_so_and_a_waiting_revision_is_its_own_status`, `test_customer_screens.py::test_the_csv_follows_the_filters_and_neutralises_formulas`, `test_customer_screens.py::test_the_queue_lists_each_exception_with_its_level_and_filters`, `test_customer_screens.py::test_an_invoice_that_reaches_no_order_is_in_the_queue_with_a_link_to_it`, `test_customer_screens.py::test_the_order_page_shows_the_figures_the_lines_and_the_invoices_counted`, `test_customer_screens.py::test_a_person_links_an_invoice_that_names_no_po_and_the_page_and_audit_say_who`, `test_customer_screens.py::test_a_line_match_by_number_and_a_rejection_need_what_they_need`, `test_customer_screens.py::test_a_rejection_keeps_the_rules_from_matching_that_invoice_again`, `test_customer_screens.py::test_closing_cancelling_and_reopening_an_order_needs_a_reason_and_the_current_version`, `test_customer_screens.py::test_every_action_needs_the_security_token_and_a_known_order`, `test_customer_screens.py::test_a_changed_invoice_keeps_its_figures_until_a_person_decides_and_the_page_offers_both_ways`, `test_customer_screens.py::test_keeping_the_accepted_figures_needs_a_reason_and_is_audited`, `test_customer_screens.py::test_using_an_uploads_figures_replaces_the_lines_and_the_order_follows`, `test_customer_screens.py::test_an_invoice_can_be_placed_from_its_own_page_and_refusals_stay_on_it`

**Latest:** Owner: Not yet run.


<a id="tc-co-17"></a>

### TC-CO-17: The reconciliation screens in Chrome: list, order page, decisions, exception queue, invoice review

**Priority:** High · **How:** Browser · **Refs:** PD-8.5, DEC-45, DEC-56, DEC-59, REQ-CO-10, REQ-CO-11, REQ-CO-13, REQ-CO-14

**Steps**

1. Open Customer orders: see status, invoiced and remaining for an order that has one partial invoice.
2. Filter by status and download the CSV.
3. Open Exceptions: see the preliminary alert for the partial invoice; an invoice with no PO reference is listed.
4. Open that invoice, choose the order, give a reason and link it; the order page shows the decision and who made it.
5. Withdraw the decision.
6. Upload a later export that changes an invoice, then keep the accepted figures with a reason.

**Expected:** In Chrome: the list shows the new columns without a second top-bar row; the filter and CSV work; the queue lists the exception and the unmatched invoice; linking from the invoice page lands on the order page showing the person's decision; withdrawing it brings the exception back; a changed invoice shows its review form and settling it clears the exception.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: Not yet run.

<details><summary>Screenshot</summary>

![TC-CO-17 in Chrome](screenshots/TC-CO-17.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-CO-17 in Chrome](screenshots/TC-CO-17-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-CO-17 in Chrome](screenshots/TC-CO-17-3.png)

</details>

<details><summary>Screenshot 4</summary>

![TC-CO-17 in Chrome](screenshots/TC-CO-17-4.png)

</details>

<details><summary>Screenshot 5</summary>

![TC-CO-17 in Chrome](screenshots/TC-CO-17-5.png)

</details>


<a id="tc-co-18"></a>

### TC-CO-18: Phase 8 security and regression: hostile uploads, the token and Origin on every change, an audit row for every action, the upgrade

**Priority:** High · **How:** Automated · **Refs:** PD-8.6, DEC-47, DEC-56, REQ-CO-13, NFR-03

**Steps**

1. Covered by the tests named.

**Expected:** Both upload pages refuse a zip bomb, a macro workbook, an outside-file trick, a sheet that claims to be huge, a zip with no workbook, binary junk, a broken workbook, too many columns and an empty file with one plain message, keep nothing and show no file contents or traceback; a missing size or odd form is refused, never a crash. Formulas and markup in a file stay text on every page and in the CSV. Every route in the three sections that changes something refuses a request with no session, with no security token and with a foreign Origin, changes nothing when empty, and never answers with a server error. Every such route is either audited or only a preview, and each action, driven for real, leaves its audit row naming the person. A populated database upgrades again, goes back and comes forward with every purchasing row unchanged, and the purchasing tests are unchanged and green.

**Automated tests:** `test_customer_security.py::test_a_hostile_file_is_refused_in_plain_words_by_both_upload_pages_and_keeps_nothing`, `test_customer_security.py::test_a_file_that_sends_no_size_or_too_many_parts_is_refused_not_crashed`, `test_customer_security.py::test_formulas_and_markup_in_a_file_stay_text_on_every_page_and_in_the_csv`, `test_customer_security.py::test_every_changing_route_needs_the_token_and_a_local_origin_and_never_answers_500`, `test_customer_security.py::test_every_route_refuses_a_request_with_no_session_in_these_sections`, `test_customer_security.py::test_every_changing_route_is_either_audited_below_or_changes_nothing`, `test_customer_security.py::test_each_action_leaves_its_audit_row_with_who_did_it`, `test_customer_security.py::test_a_populated_database_upgrades_again_and_back_without_touching_a_purchasing_record`

**Latest:** Owner: Not yet run.


<a id="tc-co-19"></a>

### TC-CO-19: T-7 end to end through the screens: customers, POs by file, two uploads on different days, every scenario, and a person settling what waits

**Priority:** High · **How:** Automated · **Refs:** PD-8.7, T-7, DEC-56, DEC-59, DEC-62, DEC-63, REQ-CO-01, REQ-CO-03, REQ-CO-06, REQ-CO-07, REQ-CO-08, REQ-CO-09, REQ-CO-10, REQ-CO-11, REQ-CO-12, REQ-CO-13, REQ-CO-14

**Steps**

1. Covered by the test named.

**Expected:** Through the web screens only, on made-up records dated from today: a customer is added, nine customer POs are imported from one file, and two QuickBooks uploads are kept on different days. The list and CSV then show: a fully billed order matched (amounts as 25.00); an old order with no invoice, in uploads that cover its time, possibly unbilled, and a young one never called that; a partly billed order with its remainder; an over-billed order; a wrong price needing review; instalments across two uploads counted once each, and a repeated invoice not counted twice; an invoice naming no PO waiting and then placed by a person with a reason; a revision changing nothing until approved and then reconciled at its new price; goods with freight, and a credit memo waiting; a customer name the app does not know chosen by a person and its order then matched. The exception queue lists the confirmed and preliminary ones, and a placed invoice leaves it.

**Automated tests:** `test_customer_e2e.py::test_the_whole_flow_from_customers_to_settled_orders`

**Latest:** Owner: Not yet run.


## Operations

<a id="tc-ops-01"></a>

### TC-OPS-01: A backup restores to exactly what was backed up; it never overwrites, never deletes, and refuses unsafe places

**Priority:** Critical · **How:** Automated · **Refs:** NFR-06, PD-6.5, docs/ENGINEERING_REVIEW.md

**Steps**

1. Covered by the tests named: a data folder with messages in the database and the stored originals is backed up, restored into a new folder, and compared row by row and hash by hash.

**Expected:** The restored database passes its integrity check and has the same rows; every original is byte for byte the same; a commit still in the write-ahead log is in the backup. Backups are owner-only. A second backup with the same name, a folder in iCloud, Desktop or Documents, and a folder inside the data folder are refused. A damaged original, a changed database or a missing manifest is refused before restore. A restore never goes over an existing database. Old backups are never removed. An upgrade of a database with data makes a safety copy first and stops if that fails. A database from a newer app is refused in plain words.

**Automated tests:** `test_backup.py::test_a_backup_restores_to_exactly_what_was_backed_up`, `test_backup.py::test_the_snapshot_holds_committed_rows_still_in_the_write_ahead_log`, `test_backup.py::test_a_backup_is_private`, `test_backup.py::test_nothing_is_overwritten_or_pruned`, `test_backup.py::test_a_synced_folder_is_refused`, `test_backup.py::test_a_backup_inside_the_data_folder_is_refused`, `test_backup.py::test_a_damaged_backup_is_refused_before_it_is_restored`, `test_backup.py::test_a_changed_database_or_a_missing_manifest_is_refused`, `test_backup.py::test_a_restore_never_goes_over_a_data_folder_that_has_a_database`, `test_backup.py::test_an_upgrade_of_a_database_with_data_makes_a_backup_first`, `test_backup.py::test_when_the_backup_fails_nothing_is_changed_and_the_app_does_not_start`, `test_backup.py::test_a_database_from_a_newer_app_is_refused_in_plain_words`, `test_backup.py::test_the_commands_back_up_and_restore_and_print_no_message_text`

**Latest:** Owner: not recorded.


<a id="tc-ops-02"></a>

### TC-OPS-02: Two people, or a double click, cannot corrupt a record

**Priority:** High · **How:** Automated · **Refs:** engineering review: race conditions

**Steps**

1. Covered by the tests named.

**Expected:** Invoice INV-1 and inv-1 are one invoice in the database as well as in the app, and a clash is a message, not a 500. The second of two people closing a line is told and the first person's record is not overwritten. Wrong passwords are counted by the database. The session row is written once a minute while idle time still counts. A message id is stored once per mailbox.

**Automated tests:** `test_concurrency.py::test_the_database_itself_treats_inv_1_and_INV_1_as_one_invoice`, `test_concurrency.py::test_a_clash_the_app_check_misses_is_a_message_not_a_crash`, `test_concurrency.py::test_the_second_of_two_people_closing_a_line_is_told_and_nothing_is_overwritten`, `test_concurrency.py::test_wrong_passwords_are_counted_by_the_database`, `test_concurrency.py::test_the_session_is_written_once_a_minute_and_idle_time_still_counts`, `test_concurrency.py::test_a_message_id_is_stored_once_per_mailbox`

**Latest:** Owner: not recorded.


<a id="tc-ops-03"></a>

### TC-OPS-03: A model server that is down fails fast and leaves the document waiting; the health check sees a broken database

**Priority:** High · **How:** Automated · **Refs:** engineering review: timeouts, health checks

**Steps**

1. Covered by the tests named. The model server is replaced by a made-up one.

**Expected:** A refused or timed-out connection is ModelUnavailable (not a failed document) after at most 5 seconds; only the wait for an answer is long. A server error is a different error. /health answers 503 'down' when the database cannot be read and says only up or down.

**Automated tests:** `test_extraction.py::test_a_server_that_is_not_there_is_unavailable_not_a_failed_document`, `test_extraction.py::test_only_the_wait_for_an_answer_is_long`, `test_web.py::test_health_says_down_when_the_database_cannot_be_read`

**Latest:** Owner: not recorded.


<a id="tc-ops-04"></a>

### TC-OPS-04: The log is useful and holds no secret, no message text, no query and no id; its files are private

**Priority:** Critical · **How:** Automated · **Refs:** DEC-13, engineering review: logging

**Steps**

1. Covered by the tests named. A wrong password, a search text, a record number and an exception message made of 'document text' are used as sentinels.

**Expected:** Each response has an X-Request-ID and Server-Timing header and exactly one log line with the method, the route with numbers masked, the status and the milliseconds. None of the sentinels appears in the log file or the captured log. An unhandled error logs its type and route only, and what the web server prints about it (the container's log) has its type and place, never its words or a database value. The log folder is 700 and the file 600, and configuring twice adds no second handler.

**Automated tests:** `test_logging.py::test_every_response_has_a_request_id_and_a_time_and_one_log_line`, `test_logging.py::test_the_log_has_the_route_and_never_the_query_text_or_the_ids`, `test_logging.py::test_no_password_or_token_reaches_the_log`, `test_logging.py::test_an_unhandled_error_logs_its_type_and_route_but_not_its_message`, `test_logging.py::test_what_the_web_server_prints_has_the_kind_of_error_and_the_place_but_not_its_words`, `test_logging.py::test_a_database_error_never_quotes_the_values`, `test_logging.py::test_the_log_files_are_private`, `test_logging.py::test_configuring_twice_adds_no_second_handler`

**Latest:** Owner: not recorded.


<a id="tc-ops-05"></a>

### TC-OPS-05: Extra security headers are sent, and HSTS only when HTTPS is really on

**Priority:** Medium · **How:** Automated · **Refs:** engineering review: TLS, headers

**Steps**

1. Covered by the tests named.

**Expected:** Permissions-Policy and Cross-Origin-Opener-Policy are on every response. Strict-Transport-Security is absent on plain HTTP and present when the https setting is on.

**Automated tests:** `test_gate.py::test_security_headers_are_on_public_responses`, `test_gate.py::test_hsts_is_sent_only_when_https_is_on`

**Latest:** Owner: not recorded.


<a id="tc-ops-06"></a>

### TC-OPS-06: A save from a page that is out of date is refused

**Priority:** High · **How:** Automated · **Refs:** DEC-52, engineering review: optimistic locking

**Steps**

1. Covered by the tests named.

**Expected:** A vendor save, a settle and a reopen made from a page drawn before someone else changed the record are refused with 'changed by someone else', change nothing, and the pages carry the version they were drawn from.

**Automated tests:** `test_closing.py::test_a_settle_from_a_stale_page_is_refused_and_changes_nothing`, `test_closing.py::test_a_reopen_from_a_stale_page_is_refused`, `test_closing.py::test_the_pages_carry_the_version_they_were_drawn_from`, `test_orders_web.py::test_a_vendor_save_from_a_stale_page_is_refused`

**Latest:** Owner: not recorded.


<a id="tc-ops-07"></a>

### TC-OPS-07: A deployment profile is chosen explicitly, and the app refuses to start when its settings do not match it

**Priority:** High · **How:** Automated · **Refs:** GL-3, DEC-101, DEC-98, ARCHITECTURE 18.3

**Steps**

1. Covered by the tests named.

**Expected:** The default profile is local and keeps today's rules. An unknown profile is refused. Pilot and production need HTTPS on and a public name (not a loopback name). No profile lets the app listen on a network address. A provider that is not on the approved list, or not built yet, is refused. Outside local, the provider and its approved list must be set explicitly, with no default.

**Automated tests:** `test_profiles.py::test_the_default_profile_is_local_and_keeps_today_rules`, `test_profiles.py::test_an_unknown_profile_is_refused`, `test_profiles.py::test_pilot_and_production_need_https_and_a_public_name`, `test_profiles.py::test_the_app_never_listens_on_a_network_address_in_any_profile`, `test_profiles.py::test_a_provider_that_is_not_approved_or_not_built_is_refused`, `test_profiles.py::test_outside_local_provider_settings_must_be_explicit`

**Latest:** Owner: not recorded.


<a id="tc-ops-08"></a>

### TC-OPS-08: With no sandbox for the reader, documents wait and the banner says so

**Priority:** High · **How:** Automated · **Refs:** GL-3, DEC-101, DEC-53, ARCHITECTURE 18.2

**Steps**

1. Covered by the tests named.

**Expected:** When the sandbox is missing, no reading process is started, the document stays stored (not failed) to be read later, the log says so once, and the health banner on every page names how many documents are waiting. When the sandbox is back the line goes.

**Automated tests:** `test_hostile.py::test_without_the_sandbox_nothing_is_read_and_the_document_waits`, `test_health.py::test_documents_waiting_for_a_missing_sandbox_show_in_the_banner`

**Latest:** Owner: not recorded.


## Purchase orders

<a id="tc-po-10"></a>

### TC-PO-10: A line closed because it is billed in full, but with fewer shipments seen than billed, shows a gap and stays closed

**Priority:** Medium · **How:** Automated · **Refs:** GL-3, DEC-99, DEC-36

**Steps**

1. Covered by the tests named.

**Expected:** A line billed in full closes as before. When its shipped quantity is below its billed quantity, the PO page adds 'Billed N, shipments seen M: billed, not all shipments seen' under the status; the line is not reopened and no alert is raised. An open line, a cancelled line and a line shipped in full show no gap.

**Automated tests:** `test_status.py::test_a_closed_line_billed_beyond_what_shipped_has_a_billing_gap_and_stays_closed`, `test_status.py::test_the_billing_gap_shows_only_on_a_closed_line`, `test_entries_web.py::test_the_po_page_shows_a_gap_when_a_line_is_billed_beyond_the_shipments_seen`

**Latest:** Owner: not recorded.


## Operations

<a id="tc-ops-09"></a>

### TC-OPS-09: Each reading records which provider read it and the size of the reply

**Priority:** Medium · **How:** Automated · **Refs:** GL-3, DEC-98

**Steps**

1. Covered by the tests named.

**Expected:** A finished reading stores the AI provider in use, the model, the prompt version, and the prompt and reply token counts, and no prompt or reply text beyond the answer already kept. Existing rows read as ollama. The database is at revision 0014.

**Automated tests:** `test_extraction_queue.py::test_a_read_is_stored_exactly_with_the_numbers_the_model_gave`, `test_backup.py::test_a_backup_restores_to_exactly_what_was_backed_up`

**Latest:** Owner: not recorded.


## Accepting documents

<a id="tc-acc-14"></a>

### TC-ACC-14: A second notice in the same email is filed as a copy only when its tracking number, lines and quantities all agree

**Priority:** High · **How:** Automated · **Refs:** PD-10.2, DEC-87, DEC-102

**Steps**

1. Covered by the tests named.

**Expected:** With the same tracking number: the same lines and quantities are filed as a copy when the first is accepted (TC-ACC-12). Another quantity of the same line, a second part (another line), or a notice that states no lines stays waiting for a person.

**Automated tests:** `test_accept.py::test_a_notice_with_the_same_tracking_number_but_another_quantity_is_not_filed_as_a_copy`, `test_accept.py::test_a_notice_for_a_second_part_under_the_same_tracking_number_is_not_filed_as_a_copy`, `test_accept.py::test_a_notice_that_states_no_lines_is_left_for_a_person_even_with_the_same_tracking_number`

**Latest:** Owner: not recorded.


## Matching

<a id="tc-match-08"></a>

### TC-MATCH-08: A PO number taken from the email's thread must follow a PO label; a vendor's sales order number is never taken

**Priority:** High · **How:** Automated · **Refs:** PD-10.2, DEC-86, DEC-102

**Steps**

1. Covered by the tests named.

**Expected:** 'Sales Order 4570001', 'sales order no. 4570001' and 'Vendor Order # 4570001' do not match our PO 4570001. A bare 'Order 4570001' does, with the note flag. A subject naming one PO and quoted text naming another of the vendor's leaves the document for a person. Two documents of one email each keep the PO they print.

**Automated tests:** `test_thread_po.py::test_a_vendors_own_sales_order_number_that_equals_one_of_our_pos_is_not_taken_as_that_po`, `test_thread_po.py::test_a_new_pos_subject_with_an_older_quoted_po_in_the_thread_leaves_it_for_a_person`, `test_thread_po.py::test_two_documents_of_one_email_each_keep_the_po_they_print`

**Latest:** Owner: not recorded.


## Operations

<a id="tc-ops-10"></a>

### TC-OPS-10: Outside the owner's Mac, secrets are read-only owner-only files that the app never writes

**Priority:** High · **How:** Automated · **Refs:** GL-4, DEC-101, ARCHITECTURE 18.4

**Steps**

1. Covered by the tests named.

**Expected:** A secret file is read; a missing one is none. A file other users can read, a link, or a folder is refused with fixed words that never show the secret. A name cannot leave the folder. put and forget refuse. The pilot and production profiles need a secrets folder; local uses the Keychain.

**Automated tests:** `test_secrets_store.py::test_a_secret_file_is_read_and_a_missing_one_is_none`, `test_secrets_store.py::test_a_secret_other_users_can_read_is_refused_without_showing_it`, `test_secrets_store.py::test_a_link_or_a_folder_in_place_of_a_secret_is_refused`, `test_secrets_store.py::test_a_secret_name_cannot_leave_the_folder`, `test_secrets_store.py::test_the_app_never_writes_or_erases_a_file_secret`, `test_secrets_store.py::test_the_profile_picks_the_store`, `test_profiles.py::test_pilot_and_production_need_a_secrets_folder`

**Latest:** Owner: not recorded.


<a id="tc-ops-11"></a>

### TC-OPS-11: The Microsoft 365 reader reads one mailbox with GET requests to Graph only, and the refusal test proves the scope

**Priority:** High · **How:** Automated · **Refs:** GL-4, DEC-101 (4), DEC-07, ARCHITECTURE 18.5

**Steps**

1. Covered by the tests named.

**Expected:** GraphSource passes the shared mail contract. Every request is a GET to graph.microsoft.com under the one mailbox's path; an address that could change the path is refused; a saved position or next link pointing elsewhere is never followed. Pages are followed, removed items skipped, a forgotten delta link re-reads the window, 429 and 503 wait for Retry-After, a refusal is in fixed words. The sign-in asks only for the default scope and never repeats Microsoft's error text; the tenant and app ids are plain settings that cannot change the sign-in address, and the scanner takes secrets from the store the profile calls for. mailbox check passes only if the own mailbox reads and the other is refused.

**Automated tests:** `test_graph.py::test_connect_graph_records_one_mailbox_and_refuses_a_second`, `test_graph.py::TestGraphSource::test_it_scans_the_inbox_and_sent_items`, `test_graph.py::TestGraphSource::test_an_empty_folder_gives_nothing_and_a_position`, `test_graph.py::TestGraphSource::test_each_message_comes_once`, `test_graph.py::TestGraphSource::test_a_message_that_arrives_later_is_returned_once`, `test_graph.py::TestGraphSource::test_the_bytes_are_handed_over_unchanged`, `test_graph.py::TestGraphSource::test_a_batch_limit_loses_nothing_and_repeats_nothing`, `test_graph.py::TestGraphSource::test_the_two_folders_are_separate`, `test_graph.py::TestGraphSource::test_a_position_it_does_not_understand_means_start_again`, `test_graph.py::TestGraphSource::test_an_unknown_folder_is_refused`, `test_graph.py::TestGraphSource::test_health_is_ok_and_then_says_what_is_wrong_without_raising`, `test_graph.py::TestGraphSource::test_reading_changes_nothing`, `test_graph.py::TestGraphSource::test_it_has_no_way_to_change_a_mailbox`, `test_graph.py::test_every_request_is_a_get_to_graph_under_the_one_mailbox`, `test_graph.py::test_a_mailbox_address_that_could_change_the_path_is_refused`, `test_graph.py::test_a_position_pointing_elsewhere_is_not_followed`, `test_graph.py::test_a_next_link_to_another_address_is_refused`, `test_graph.py::test_a_delta_link_graph_forgets_means_read_the_window_again`, `test_graph.py::test_throttling_waits_for_retry_after_then_succeeds`, `test_graph.py::test_a_refusal_of_the_mailbox_says_so_in_fixed_words`, `test_graph.py::test_the_sign_in_asks_for_the_default_scope_and_never_repeats_microsofts_error_text`, `test_graph.py::test_the_refusal_test_passes_only_when_the_other_mailbox_is_refused`, `test_graph.py::test_the_refusal_test_does_not_pass_when_the_app_cannot_read_its_own_mailbox`, `test_graph.py::test_missing_secrets_are_reported_without_naming_values`, `test_graph.py::test_the_tenant_and_app_ids_are_plain_settings_that_cannot_change_the_sign_in_address`, `test_graph.py::test_the_scanner_reads_secrets_from_the_store_the_profile_calls_for`, `test_mail_readonly.py::test_the_mail_package_calls_nothing_that_changes_a_mailbox_or_a_file`, `test_mail_readonly.py::test_the_mail_package_names_no_write_address_or_scope`

**Latest:** Owner: not recorded.


<a id="tc-ops-12"></a>

### TC-OPS-12: The Anthropic provider sits behind the one gateway: approved, fixed host, closed schema, counted retries, a daily ceiling, every call recorded

**Priority:** Critical · **How:** Automated · **Refs:** GL-4, DEC-98, DEC-09, ARCHITECTURE 18.6

**Steps**

1. Covered by the tests named. Nothing reaches Anthropic: the SDK is given a pretend API.

**Expected:** Anthropic runs only outside the local profile, only when approved, with a Claude model, an effort level and a daily token ceiling set. Each call goes to api.anthropic.com whatever the environment says, with the key from the secrets store, the fixed instructions cached, the document fenced, the schema closed, and no temperature or fallback model. 429, 529 and 5xx are retried at most three times, honouring retry-after, and the count is kept; after that, or with a refused or missing key, documents wait and the banner says why. Other refusals are not retried and their words hold no document text or key. A refusal or a cut-off reply goes to a person. A reading queued for the local model is never sent to Claude. Past the day's ceiling documents wait until the next day, and the count survives a restart. Each reading keeps provider, model, tokens, cache tokens, retries, request id and stop reason, never text.

**Automated tests:** `test_llm_anthropic.py::test_a_document_is_read_with_the_fixed_host_the_key_the_cache_and_the_closed_schema`, `test_llm_anthropic.py::test_each_call_is_recorded_without_its_text`, `test_llm_anthropic.py::test_the_closed_schema_closes_every_object_and_leaves_the_original_alone`, `test_llm_anthropic.py::test_a_question_goes_through_the_same_door`, `test_llm_anthropic.py::test_busy_answers_are_retried_honouring_retry_after_and_the_count_is_kept`, `test_llm_anthropic.py::test_after_three_retries_the_document_waits_and_the_banner_has_a_reason`, `test_llm_anthropic.py::test_a_refused_request_is_not_retried_and_says_nothing_from_the_reply`, `test_llm_anthropic.py::test_a_refused_key_makes_documents_wait_rather_than_fail`, `test_llm_anthropic.py::test_no_key_means_no_call`, `test_llm_anthropic.py::test_a_refusal_goes_to_a_person_and_no_other_model_is_tried`, `test_llm_anthropic.py::test_a_reply_cut_off_at_the_limit_is_a_bad_answer`, `test_llm_anthropic.py::test_a_reading_queued_for_the_local_model_is_not_sent_to_claude`, `test_llm_anthropic.py::test_past_the_daily_ceiling_documents_wait_until_the_next_day`, `test_llm_anthropic.py::test_the_ceiling_survives_a_restart_and_a_damaged_count_reads_as_zero`, `test_llm_anthropic.py::test_reachable_means_a_key_and_room_under_the_ceiling_without_a_call`, `test_llm_anthropic.py::test_anthropic_is_refused_in_the_local_profile`, `test_llm_anthropic.py::test_anthropic_needs_a_claude_model_an_effort_and_a_ceiling`, `test_llm_anthropic.py::test_anthropic_must_be_on_the_approved_list`, `test_llm_anthropic.py::test_ollama_is_not_given_a_claude_model`, `test_llm_anthropic.py::test_the_settings_are_read_from_the_environment`, `test_health.py::test_documents_waiting_on_the_ai_provider_show_in_the_banner`, `test_extraction_queue.py::test_each_reading_keeps_the_whole_call_record_without_text`

**Latest:** Owner: not recorded.


<a id="tc-ops-13"></a>

### TC-OPS-13: The app image runs as one non-root process on a read-only root, holds no real document, and refuses a bad configuration

**Priority:** High · **How:** Terminal · **Refs:** GL-4, DEC-13, DEC-101, ARCHITECTURE 18.1

**Steps**

1. Start Docker.
2. Run scripts/container_check.sh.

**Expected:** The image builds (about 611 MB) and the app becomes healthy with no capabilities, no-new-privileges and a read-only root. It runs as the app user, /data is writable, Tesseract is present, exactly one app process runs, and real-docs, tests and docs are not in the image. A pilot with no provider settings, and one naming a provider that is not approved, both refuse to start. The script ends with 'All container checks passed.'

**Latest:** Owner: not recorded.


<a id="tc-ops-14"></a>

### TC-OPS-14: On Linux every document is read in the reader container, as its own user, with no network, data or writes, and a reader that is set up wrongly reads nothing

**Priority:** Critical · **How:** Terminal · **Refs:** GL-4, DEC-101 (1), DEC-53, DEC-13, ARCHITECTURE 18.2

**Steps**

1. Start Docker.
2. Run scripts/container_check.sh.

**Expected:** The reader passes its own self-check and serves. The app proves the fence before the first document and reads a text and an email through it; a PDF bomb is refused; a reading past its time limit is stopped, nothing of it is left behind (not even a zombie), and the next document is read. No user in the app container but the app can use the reader, and the socket is closed to other users. A reader with no init, with a network, that can see the data, or with a writable root serves nothing. The unit tests cover the protocol, the refusals, the caller check and DEF-050 to DEF-052. The script ends with 'All container checks passed.'

**Automated tests:** `test_reader_service.py::test_a_document_is_passed_to_a_fresh_reading_process_as_the_worker_user`, `test_reader_service.py::test_the_probe_runs_as_the_same_user_under_the_same_limits`, `test_reader_service.py::test_a_stop_and_its_reason_go_back_to_the_app`, `test_reader_service.py::test_anything_unexpected_gets_no_answer_and_runs_nothing`, `test_reader_service.py::test_only_the_app_user_is_answered`, `test_reader_service.py::test_the_self_check_needs_every_fence`, `test_reader_service.py::test_as_process_one_or_without_a_passing_self_check_it_serves_nothing`, `test_reader_service.py::test_the_app_reads_through_the_reader_once_it_has_passed_its_probe`, `test_reader_service.py::test_the_readers_stop_reasons_mean_what_they_mean_on_a_mac`, `test_reader_service.py::test_an_answer_past_the_limit_is_a_flood`, `test_reader_service.py::test_a_reader_that_cannot_be_reached_leaves_the_document_waiting_without_hanging`, `test_reader_service.py::test_a_reader_that_goes_away_after_passing_is_proved_again`, `test_reader_service.py::test_without_a_socket_the_mac_sandbox_is_still_the_reader`, `test_reader_service.py::test_in_the_container_a_stop_reaches_every_process_of_the_worker_user`, `test_reader_service.py::test_the_reading_process_sets_no_limits_outside_linux`

**Latest:** Owner: not recorded.


<a id="tc-ops-15"></a>

### TC-OPS-15: Each night the app makes an encrypted restic backup of the database and every original, keeps 35, says when it fails, and restores it

**Priority:** Critical · **How:** Automated · **Refs:** GL-4, PD-6.5, NFR-06, ARCHITECTURE 18.7

**Steps**

1. Covered by the tests named, which use a stand-in for restic.
2. With Docker running, scripts/container_check.sh runs the real restic in the real image.

**Expected:** A night makes the backup folder, copies it with restic (the password only as a file name, in a cleared environment, with the night's time in UTC), keeps 35 daily copies grouped by host alone (DEF-068), checks the repository and removes the staging folder. A failing step, an unsafe or missing password file, an unmounted backup folder and a network repository each fail in fixed words with no restic output, and the old success is kept. The banner says when backups are not set up or none worked for 36 hours. The loop runs at the set time, soon after a stale start and an hour after a failure. A restore from restic goes only into an empty folder and takes only a snapshot id. In the real image: the repository holds no readable text, a second night adds a copy, a second run on that day leaves one copy for it, a wrong password opens nothing, the latest copy restores and a stored original comes back byte for byte, and a damaged repository is a failed night.

**Automated tests:** `test_offsite.py::test_a_night_makes_a_backup_copies_it_trims_checks_and_leaves_no_staging`, `test_offsite.py::test_the_password_goes_to_restic_as_a_file_never_in_its_arguments_or_environment`, `test_offsite.py::test_the_second_night_does_not_start_the_repository_again`, `test_offsite.py::test_a_failing_step_is_recorded_in_fixed_words_and_leaves_no_staging`, `test_offsite.py::test_without_a_safe_password_file_restic_is_never_started`, `test_offsite.py::test_a_backup_folder_that_is_not_mounted_is_not_made_up`, `test_offsite.py::test_a_repository_that_is_a_network_address_is_refused`, `test_offsite.py::test_the_banner_says_when_backups_are_missing_or_old`, `test_offsite.py::test_outside_the_owners_mac_no_repository_is_a_banner_and_on_the_mac_it_is_not`, `test_offsite.py::test_a_damaged_status_file_reads_as_nothing_yet`, `test_offsite.py::test_the_loop_runs_at_the_set_time_soon_after_a_stale_start_and_an_hour_after_a_failure`, `test_offsite.py::test_the_loop_does_nothing_without_a_repository`, `test_offsite.py::test_the_time_of_day_must_be_a_time`, `test_offsite.py::test_a_restore_from_restic_gives_back_the_database_and_every_original`, `test_offsite.py::test_a_restore_goes_only_into_an_empty_folder_and_names_only_a_snapshot`, `test_offsite.py::test_the_restore_command_takes_a_restic_copy`

**Latest:** Owner: not recorded.


<a id="tc-ops-16"></a>

### TC-OPS-16: The whole test suite passes on Linux with every document read through the reader container, in CI on every push

**Priority:** Critical · **How:** Terminal · **Refs:** GL-4, DEC-53, DEC-101 (1), ARCHITECTURE 18.2, ARCHITECTURE 18.9

**Steps**

1. Start Docker.
2. Run scripts/linux_tests.sh (all tests), or give it test files to run only those.

**Expected:** The image's test stage runs pytest as the app user with the app pointed at the reader container's socket, so every document the tests read, the hostile ones included (DEC-53's bombs and loops), goes through the container's fence. The tests that stand in for the macOS reading path skip themselves there; their Linux twins stop a reading at its time limit and keep a hostile file name or kind from ever reaching the reader. Nothing of any reading is left in the reader afterwards. The script ends with 'All Linux tests passed.' GitHub's Linux job also runs ruff, mypy, the real-documents guard, the test record check and scripts/container_check.sh.

**Automated tests:** `test_hostile.py::test_a_reading_past_its_time_limit_is_stopped_in_the_reader_container_and_the_next_one_works`, `test_hostile.py::test_a_hostile_file_name_or_kind_is_cleaned_before_it_is_sent_to_the_reader`

**Latest:** Owner: not recorded.


<a id="tc-ops-17"></a>

### TC-OPS-17: A version tag on a commit that passed CI pushes the runtime image to GitHub's registry, and an image with anything that must stay out is refused

**Priority:** High · **How:** Terminal · **Refs:** GL-4, DEC-13, ARCHITECTURE 18.9

**Steps**

1. Start Docker and a local registry (docker run -d -p 127.0.0.1:5055:5000 registry:2).
2. In a clean committed copy, run scripts/release_image.sh localhost:5055/test/po-dashboard v0.0.1.
3. Run it again with the tag 'main', and with an upper-case registry name.
4. Read the registry's tag list (curl localhost:5055/v2/test/po-dashboard/tags/list).

**Expected:** The script builds the image, finds no real-docs, tests, data, .git, deploy folder, key, env file or database in it, starts it, pushes it under the version tag and the commit's short id, and prints its digest. A tag that is not vN.N.N and a name with capitals are refused before anything is built. The release workflow (.github/workflows/release.yml) runs only on a tag, and only releases a commit that is on main and whose four checks (macos, linux, the OSV-Scanner and zizmor scans; the latest run of each) all passed. The Dockerfile's base images are pinned by digest.

**Automated tests:** `test_release_gate.py::test_the_release_needs_every_check_that_main_needs`, `test_release_gate.py::test_the_base_images_are_pinned_by_digest`

**Latest:** Owner: not recorded.


<a id="tc-ops-18"></a>

### TC-OPS-18: The install script refuses a wrong setting before it changes anything, saves secrets read-only, never prints or replaces one, and can be run again

**Priority:** Critical · **How:** Terminal · **Refs:** GL-5, ARCHITECTURE 18.4, OPERATIONS 17

**Steps**

1. Start Docker.
2. Run scripts/install_check.sh (it runs deploy/install.sh in a throwaway Ubuntu container with made-up secrets).

**Expected:** Ten wrong settings (an image not pinned by digest, a bad tenant id, a bad mailbox, the same mailbox twice, a host with no dot, a non-Claude model, an unknown effort, a zero token ceiling, 999 days, a Linux path for the backup folder) are each refused with STOP before anything is written. A good run saves the four secrets as owner-only files (0400, owner 10001, folder 0500), cleans the thumbprint, writes the settings with the host, the one approved provider and the image digest, turns off the C: drive and Windows programs in wsl.conf, and puts the one backup folder in fstab with its spaces escaped. No secret is in a settings file or printed (the backup password is shown once, by design). A second run keeps every secret, so the backup password is never replaced, and does not repeat the fstab line. A missing secret stops a non-interactive run. Support access is off unless asked for; with --enable-support-access it is exactly five sudo rules (no wildcard, valid for visudo) and support.sh runs status, bundle, logs and restart and refuses anything else, extra words, and a rollback with nothing to go back to; an update keeps the earlier image and rollback restores it; --disable-support-access removes the rules. The script ends with 'All install checks passed.'

**Latest:** Owner: not recorded.


<a id="tc-ops-19"></a>

### TC-OPS-19: Pilot dry run on the Mac: the installed settings start the real two containers, the fences hold, and the nightly backup restores

**Priority:** Critical · **How:** Terminal · **Refs:** GL-5, OPERATIONS 17 D1 to D5, E1 to E3, ARCHITECTURE 18.1, 18.3, 18.7

**Steps**

1. Start Docker.
2. Run scripts/pilot_dry_run.sh (about 4 minutes). It runs deploy/install.sh, starts deploy/compose.yaml as the pilot profile with made-up secrets, and checks each item.

**Expected:** The app is healthy as the pilot profile. A missing host name, no HTTPS and a provider off the approved list are each refused, naming the setting. The app answers its own host name and refuses another. With the reader stopped the app sees no sandbox, and with it back reading resumes. No secret shows in compose config, docker inspect, the image history or the settings files; the app sees its four secrets read-only and cannot write there. The first admin can be created and listed. The nightly backup runs with the real restic and the installed password, the banner is quiet, one snapshot is in the repository, a restore into an empty folder opens with the same account, and a wrong password does not open the backup. The script ends with 'All pilot dry-run checks passed.' D6 (mail is never sent, moved or deleted) is tests/test_mail_readonly.py.

**Automated tests:** `test_mail_readonly.py::test_no_module_in_the_app_can_send_mail`, `test_mail_readonly.py::test_the_mail_package_calls_nothing_that_changes_a_mailbox_or_a_file`, `test_mail_readonly.py::test_the_mail_package_names_no_write_address_or_scope`

**Latest:** Owner: not recorded.


<a id="tc-ops-20"></a>

### TC-OPS-20: The support bundle holds counts and fixed words only, the verdict names each trouble in words, and the watch exits 0, 1 or 2

**Priority:** High · **How:** Terminal · **Refs:** GL-5, DEC-13, DEC-98 (4), ARCHITECTURE 18.12, OPERATIONS 18

**Steps**

1. uv run pytest tests/test_support.py
2. scripts/watch_check.sh (a pretend ssh and curl and canned bundles; no network).

**Expected:** A bundle made from a database holding a marker in a subject, a sender, a file name, a model answer, a mailbox address and a secret file contains none of them; an address in a log line is masked, not dropped. It carries the counts of documents, extractions, alerts and model calls, the banner, backup age, disk and token use. The verdict says, at the right level and in words: a mailbox not read for 45 minutes, a mailbox needing reconnection, no safe reader, a backup 40 hours old or never made or not set up, a disk at 8 or 15 percent, the token ceiling at 85 and 100 percent, nine failed documents, and any banner line; a healthy pilot has only ok lines. The verdict exits 1 only when something is red. The watch exits 0 when healthy, 1 on a red finding or a failing /health, 2 when the PC cannot be reached, and refuses a host name with shell characters.

**Automated tests:** `test_support.py::test_the_bundle_has_counts_and_no_text_from_any_document_address_or_secret`, `test_support.py::test_a_healthy_pilot_has_nothing_red_or_amber`, `test_support.py::test_each_trouble_is_named_in_words_at_the_right_level`, `test_support.py::test_the_verdict_exits_1_only_when_something_is_red`, `test_support.py::test_the_command_writes_the_bundle_to_a_file`

**Latest:** Owner: not recorded.


## Audit

<a id="tc-aud-03"></a>

### TC-AUD-03: Every route that changes something is on one list with the audit action it writes, and a new route fails until it is added

**Priority:** High · **How:** Automated · **Refs:** NFR-03, REQ-CO-13, DEC-25

**Steps**

1. uv run pytest tests/test_audit_coverage.py

**Expected:** All 57 changing routes in the app (53 audited and 4 previews; sign-in and out, people, settings, assistant, customer orders, customers, failed documents, entries, follow-ups, mailboxes, purchase orders, QuickBooks load, review, sales invoices, vendors) are on the list in the test with the audit action each writes, or are marked as changing nothing (a preview). A route added anywhere without being listed fails the test; so does a listed action that no code writes.

**Automated tests:** `test_audit_coverage.py::test_every_changing_route_in_the_app_is_listed_with_what_it_audits`, `test_audit_coverage.py::test_every_action_on_the_list_is_really_written_by_the_code`

**Latest:** Owner: not recorded.


## Security and data safety

<a id="tc-sec-07"></a>

### TC-SEC-07: The GitHub workflows pass zizmor's audit, on every push and weekly

**Priority:** High · **How:** Terminal · **Refs:** ARCHITECTURE 18.9, DEF-053

**Steps**

1. uvx zizmor==1.32.0 --offline .github/workflows (or the 'workflows' job of .github/workflows/security.yml, which also checks with GitHub's API that each pinned commit really belongs to its action).

**Expected:** Every workflow parses, and zizmor reports no finding, also with --persona auditor: actions pinned by commit, checkouts that do not leave the token on disk, permissions that are read-only unless a job needs more (each explained), no workflow text built from untrusted input, one release at a time.

**Latest:** Owner: not recorded.


<a id="tc-sec-08"></a>

### TC-SEC-08: No known vulnerability in the Python packages, and none with a published fix in the runtime image

**Priority:** High · **How:** Terminal · **Refs:** ARCHITECTURE 18.9, NFR-08

**Steps**

1. scripts/osv_scan.sh --image (needs Docker), or the 'dependencies' job of .github/workflows/security.yml, which runs on every push and every Monday.

**Expected:** OSV-Scanner, an exact release checked against its pinned checksum, reads the 93 packages of uv.lock and finds no known vulnerability, and builds the runtime image and finds no issue with a published fix (--image-strict, as CI runs it). Debian 12 issues with no fix in Debian 12 are listed by severity, not failed. An issue accepted for a reason is in osv-scanner.toml with an end date, after which the scan fails again. restic is built from its released source, checked against restic's published checksum, with the Go and parts the Dockerfile and deploy/restic/go.mod name, and without self-update; its modules are scanned like Caddy's.

**Automated tests:** `test_release_gate.py::test_restic_is_built_from_its_checked_source_with_the_fixed_parts_and_cannot_update_itself`

**Latest:** Owner: not recorded.


<a id="tc-sec-09"></a>

### TC-SEC-09: No secret anywhere in the Git history, on GitHub or only on this Mac

**Priority:** Critical · **How:** Terminal · **Refs:** DEC-13, NFR-08

**Steps**

1. gitleaks git . --log-opts=--all --redact (Gitleaks 8.30.1, its checksum checked), over every commit in every ref, local ones included.
2. For each finding, is its commit reachable from a ref on GitHub (git ls-remote origin)?

**Expected:** No secret. A finding a person has checked and found harmless is listed in .gitleaksignore with the reason.

**Latest:** Owner: not recorded.


<a id="tc-sec-10"></a>

### TC-SEC-10: A Microsoft sign-in token is refused for each thing wrong with it

**Priority:** Critical · **How:** Automated · **Refs:** PT-B.2.1, DEC-109, ARCHITECTURE 19.3

**Steps**

1. uv run pytest tests/test_entra_token.py

**Expected:** Only a token signed with RS256 by a key from the one tenant's address, from that tenant, for this app, in time, with the hashed nonce, mfa, a member (not a guest) and an object id gives a person. No signature, HS256, another key, an unknown key, changed claims, another issuer, a v1 token, another audience, expired, not yet valid or a missing claim is refused. Only a token Microsoft really signed is marked genuine. No refusal holds any part of the token. A tenant or app that is not an id (common, organizations, a domain) is refused.

**Automated tests:** `test_entra_token.py::test_a_good_token_gives_the_person`, `test_entra_token.py::test_the_keys_come_from_the_one_tenant_over_https`, `test_entra_token.py::test_a_tenant_or_app_that_is_not_an_id_is_refused`, `test_entra_token.py::test_a_token_that_does_not_verify_is_refused_and_is_not_called_genuine`, `test_entra_token.py::test_a_genuine_token_that_breaks_a_rule_is_refused`, `test_entra_token.py::test_an_empty_nonce_never_matches`, `test_entra_token.py::test_keys_that_cannot_be_read_refuse_everyone_in_their_own_words`, `test_entra_token.py::test_unknown_key_ids_do_not_fetch_the_keys_again_and_again`, `test_entra_token.py::test_no_refusal_holds_any_part_of_the_token`, `test_entra_token.py::test_msal_still_sends_microsoft_the_hash_of_the_nonce`

**Latest:** Owner: not recorded.


<a id="tc-sec-11"></a>

### TC-SEC-11: Only a person in People gets in with Microsoft, and is linked once

**Priority:** Critical · **How:** Automated · **Refs:** PT-B.2.2, DEC-109, ARCHITECTURE 19.3

**Steps**

1. uv run pytest tests/test_entra_signin.py

**Expected:** The first sign-in links the person an admin added; after that only the Microsoft object id counts, so a changed or reused email gives nobody else access. A valid account not in People, a disabled person, a sign-in without mfa and a guest are refused; disabling someone ends their session. An admin can unlink an account that was made again, which ends its sessions and is audited.

**Automated tests:** `test_entra_signin.py::test_an_admin_can_unlink_a_recreated_account`, `test_entra_signin.py::test_unlinking_is_for_admins_and_the_server_only`, `test_entra_signin.py::test_the_sign_in_page_offers_microsoft_and_no_password`, `test_entra_signin.py::test_what_is_asked_of_microsoft`, `test_entra_signin.py::test_a_person_in_people_gets_in_and_is_linked_once`, `test_entra_signin.py::test_after_the_link_only_the_object_id_counts`, `test_entra_signin.py::test_a_valid_account_that_is_not_in_people_is_refused`, `test_entra_signin.py::test_a_disabled_person_is_refused_and_not_linked`, `test_entra_signin.py::test_disabling_someone_ends_their_session_at_once`, `test_entra_signin.py::test_a_genuine_token_that_breaks_a_rule_is_audited`

**Latest:** Owner: not recorded.


<a id="tc-sec-12"></a>

### TC-SEC-12: The way back from Microsoft accepts only this browser's own, recent sign-in and leaks nothing

**Priority:** Critical · **How:** Automated · **Refs:** PT-B.2.2, DEC-109, ARCHITECTURE 19.3

**Steps**

1. uv run pytest tests/test_entra_signin.py

**Expected:** A callback with no cookie, a forged one, another browser's, a wrong or missing state, or an old sign-in is refused with nothing sent to Microsoft and nothing written. Errors are answered in the app's words. No code, state or token is logged, stored or shown. At most eight exchanges run at once and two from one address. When Microsoft does not answer, one visitor waits and everyone else is answered at once.

**Automated tests:** `test_entra_signin.py::test_the_flow_cookie_is_locked_down_and_holds_nothing_readable`, `test_entra_signin.py::test_a_callback_without_this_browsers_own_sign_in_is_refused`, `test_entra_signin.py::test_a_wrong_or_missing_state_is_refused`, `test_entra_signin.py::test_an_old_sign_in_is_refused`, `test_entra_signin.py::test_an_error_from_microsoft_is_answered_in_our_words`, `test_entra_signin.py::test_a_refused_exchange_and_an_unreachable_microsoft`, `test_entra_signin.py::test_one_address_cannot_take_every_place_and_there_is_a_limit_in_all`, `test_entra_signin.py::test_one_press_waits_for_a_silent_microsoft_and_the_others_are_answered_at_once`, `test_entra_signin.py::test_a_failure_to_reach_microsoft_is_remembered_for_a_while`, `test_entra_signin.py::test_no_code_state_or_token_is_logged_stored_or_shown`

**Latest:** Owner: not recorded.


<a id="tc-sec-13"></a>

### TC-SEC-13: In production no password route works; local and pilot sign in as before

**Priority:** Critical · **How:** Automated · **Refs:** PT-B.2.2, DEC-109, ARCHITECTURE 19.3

**Steps**

1. uv run pytest tests/test_entra_signin.py

**Expected:** Password sign-in, change password, reset and unlock are off in production, new people get no password, and a password session brought from the pilot does not count. Production needs real tenant and app ids, one public name and the certificate. local and pilot keep the password page and have no Microsoft routes. The migration keeps every session and audit name.

**Automated tests:** `test_entra_signin.py::test_no_password_route_works_in_production`, `test_entra_signin.py::test_signing_out_clears_the_production_cookie`, `test_entra_signin.py::test_a_password_session_brought_from_the_pilot_does_not_count`, `test_entra_signin.py::test_the_commands_on_the_server_make_no_passwords`, `test_entra_signin.py::test_production_needs_a_real_tenant_id`, `test_entra_signin.py::test_production_needs_exactly_one_public_name_and_the_certificate`, `test_entra_signin.py::test_local_and_pilot_sign_in_as_before`, `test_entra_signin.py::test_the_migration_keeps_every_session_and_who_did_what`

**Latest:** Owner: not recorded.


<a id="tc-sec-14"></a>

### TC-SEC-14: The emergency sign-in is closed until opened on the server, needs both factors and is seen by every admin

**Priority:** Critical · **How:** Automated · **Refs:** PT-B.2.3, OPEN-56, DEC-109, ARCHITECTURE 19.3

**Steps**

1. uv run pytest tests/test_break_glass.py

**Expected:** The page answers only for an hour after it is opened on the server. It needs the password and a current 6-digit code; a code works once. Five wrong tries lock it, and opening it again clears that. Closing it or changing the password ends its sessions. Only an admin signed in with Microsoft sets the password. It is not a person in People and not the last admin. Opening, each try and each sign-in are audited, and every admin sees a banner. Production does not start without a good code secret; local and pilot have none of it.

**Automated tests:** `test_break_glass.py::test_the_codes_are_rfc_6238s`, `test_break_glass.py::test_closed_until_opened_on_the_server`, `test_break_glass.py::test_it_closes_by_itself_after_an_hour`, `test_break_glass.py::test_both_factors_get_in_as_an_admin`, `test_break_glass.py::test_one_factor_is_not_enough`, `test_break_glass.py::test_a_code_works_once_and_a_phone_may_be_one_step_off`, `test_break_glass.py::test_five_wrong_tries_lock_it_and_opening_again_clears_that`, `test_break_glass.py::test_closing_ends_its_sessions_and_so_does_a_new_password`, `test_break_glass.py::test_only_an_admin_signed_in_with_microsoft_sets_the_password`, `test_break_glass.py::test_a_weak_or_mistyped_password_is_refused`, `test_break_glass.py::test_it_is_not_a_person`, `test_break_glass.py::test_every_admin_is_told_when_it_is_open_and_after_it_was_used`, `test_break_glass.py::test_no_password_or_code_secret_is_stored_or_shown`, `test_break_glass.py::test_production_does_not_start_without_a_good_code_secret`, `test_break_glass.py::test_local_and_pilot_have_no_emergency_page_or_command`

**Latest:** Owner: not recorded.


## Operations

<a id="tc-ops-21"></a>

### TC-OPS-21: po-dashboard backup-now runs the nightly backup on demand and says in fixed words how it went

**Priority:** High · **How:** Automated · **Refs:** GL-5, OPERATIONS 17 E1, ARCHITECTURE 18.7

**Steps**

1. uv run pytest tests/test_offsite.py::test_backup_now_runs_the_nightly_job_and_says_in_fixed_words_how_it_went
2. scripts/pilot_dry_run.sh (its E1 step runs the command in the pilot containers with the real restic).

**Expected:** The command runs the same job and writes the same status record as the nightly loop, so the banner goes quiet. It prints 'Backed up. N copies are kept' on success (exit 0); on a failed step it prints 'The backup did not work: <fixed reason>' and exits 1, with no restic output, no password and no path; with no repository set it says so and exits 1.

**Automated tests:** `test_offsite.py::test_backup_now_runs_the_nightly_job_and_says_in_fixed_words_how_it_went`

**Latest:** Owner: not recorded.


<a id="tc-ops-22"></a>

### TC-OPS-22: On the client's PC, WSL belongs to an account kept for the app only, and Windows itself cannot open the app

**Priority:** Critical · **How:** Owner only · **Refs:** GL-5, OPERATIONS 17 C4, OPERATIONS 17 C6, ARCHITECTURE 18.1

**Steps**

1. At the PC, after C2 to C5: run deploy/windows/check-after-restart.ps1 in PowerShell.
2. Signed in as a Windows user other than WSL's account, run wsl -l.

**Expected:** PASS for 'WSL's account is not an administrator', 'Windows itself cannot open the app: localhost forwarding is off' and 'Windows programs cannot be started from Linux'. The other user's wsl -l lists no Ubuntu. register-keep-wsl-task.ps1 wrote localhostForwarding=false into that account's .wslconfig and refuses networkingMode=mirrored.

**Automated tests:** `test_release_gate.py::test_the_windows_side_keeps_wsl_to_one_account_and_off_windows_localhost`

**Latest:** Owner: not recorded.


<a id="tc-ops-23"></a>

### TC-OPS-23: The cloud server's template lets in HTTPS only, gives the server no more than it needs and keeps its fences

**Priority:** Critical · **How:** Automated · **Refs:** GL-7, PT-B.1, DEC-107, ARCHITECTURE 19

**Steps**

1. uv run pytest tests/test_azure_template.py (needs the Bicep command: ~/.local/bin/bicep, BICEP or the path; PO_REQUIRE_BICEP=1 makes a missing command a failure, as in CI).
2. Break the template on purpose (open port 22, give the server Contributor, turn off purge protection, leave SSH on in cloud-init) and run it again.

**Expected:** main.bicep and backup.bicep and both example parameter files compile with no warning. Only TCP 443 is allowed in (and only when publicHttps is true) and there is no rule for 22 or 3389; a deny-all follows. What is let out is exactly: HTTPS, Tailscale's two UDP ports, Azure's DNS and VM agent address, and the metadata address. The VM has its own identity, no password, trusted launch and one static public address. Its only role is Key Vault Secrets User on the one vault (a person may be given Secrets Officer; Owner, Contributor, access administrators and the data-owner roles appear nowhere). The vault has RBAC, soft delete, purge protection and a deny-by-default network rule. The data disk has no network access and a delete lock. The first-start file turns SSH off, never formats a disk that holds data, uses https only, sends the vault token only to the vault's own address, puts secrets in memory in the pilot's layout, and carries Docker's key with Docker's published fingerprint. The backup storage has no public access, TLS 1.2, a deny-by-default firewall, versioning and soft delete, a lock, and gives the server write access to one container only. Each deliberate break fails a test.

**Automated tests:** `test_azure_template.py::test_both_templates_and_their_examples_compile_without_a_warning`, `test_azure_template.py::test_the_example_parameter_files_hold_only_placeholders`, `test_azure_template.py::test_only_https_is_let_in_and_no_administration_port_is_open`, `test_azure_template.py::test_what_is_let_out_is_a_short_fixed_list`, `test_azure_template.py::test_the_server_has_no_password_no_ssh_key_it_can_use_and_one_address`, `test_azure_template.py::test_the_server_may_only_read_the_key_vault_and_no_one_is_given_more`, `test_azure_template.py::test_the_key_vault_cannot_be_purged_and_only_the_servers_subnet_reaches_it`, `test_azure_template.py::test_the_data_disk_is_locked_and_has_no_network_access`, `test_azure_template.py::test_the_alerts_and_the_budget_reach_the_people_named`, `test_azure_template.py::test_the_first_start_file_keeps_its_fences`, `test_azure_template.py::test_the_docker_key_in_the_first_start_file_is_dockers`, `test_azure_template.py::test_the_backup_storage_cannot_be_reached_or_damaged_from_the_server`, `test_azure_template.py::test_the_server_may_write_into_one_container_and_nothing_else_of_the_backups`

**Latest:** Owner: not recorded.


<a id="tc-ops-24"></a>

### TC-OPS-24: Caddy answers on 443 only, with no admin interface; a forged address header, an oversized request and a wrong host name get nowhere

**Priority:** Critical · **How:** Automated · **Refs:** GL-7, PT-B.2.4, DEC-109, DEC-110, ARCHITECTURE 19.3

**Steps**

1. uv run pytest tests/test_front_door.py
2. With Docker running: scripts/caddy_check.sh (builds the image and attacks it beside a stand-in app).

**Expected:** The image is built with Go 1.27.5 or later from pinned parts, holds no shell and runs as user 10002 with no capability. Only TCP 443 listens: no admin interface, no port 80, nothing on UDP. The certificate is asked from Let's Encrypt by TLS-ALPN only. Only the configured name gets an answer. A visitor's X-Forwarded-For, Forwarded and X-Real-IP do not reach the app. 2 MB uploads pass; 4 MB, too many headers and a request that never ends are refused. A callback's code, state and cookie are not in the log when the app is down. Without the server's port rule it cannot open 443.

**Automated tests:** `test_front_door.py::test_the_front_door_has_no_admin_interface_no_access_log_and_opens_443_only`, `test_front_door.py::test_the_front_door_container_is_not_root_and_can_write_only_its_certificate`, `test_front_door.py::test_the_production_app_answers_to_the_one_name_caddy_answers_to`, `test_front_door.py::test_the_front_door_is_built_from_pinned_parts_and_has_no_shell`

**Latest:** Owner: not recorded.


<a id="tc-ops-25"></a>

### TC-OPS-25: The sign-in registration asks for one tenant, one return address, three scopes and two claims, and nothing else

**Priority:** High · **How:** Automated · **Refs:** GL-7, PT-B.2.5, DEC-109, ARCHITECTURE 19.3

**Steps**

1. uv run pytest tests/test_entra_registration.py

**Expected:** deploy/azure/entra-app.json is for one tenant only, with one return address (the app's callback), the delegated openid, profile and email permissions, the acct and amr claims in the ID token, no token in an address and nothing else. The steps turn on assignment required, admin consent and a second factor, use a certificate and never a client secret, and name the secrets the app reads.

**Automated tests:** `test_entra_registration.py::test_the_registration_is_for_one_tenant_and_one_return_address_the_app_answers`, `test_entra_registration.py::test_the_registration_asks_to_sign_people_in_and_for_nothing_more`, `test_entra_registration.py::test_the_registration_asks_for_the_two_claims_the_token_check_needs`, `test_entra_registration.py::test_the_steps_turn_on_assignment_and_a_second_factor_and_name_the_secrets_the_app_reads`

**Latest:** Owner: not recorded.


<a id="tc-ops-26"></a>

### TC-OPS-26: On the cloud server only root and the app can ask Azure who the server is; Caddy and everyone else are refused

**Priority:** Critical · **How:** Automated · **Refs:** GL-7, PT-B.2, PT-B.3.1, DEF-064, DEC-111, ARCHITECTURE 19.4

**Steps**

1. uv run pytest tests/test_azure_template.py
2. With Docker running: scripts/fence_check.sh (takes the rules out of deploy/azure/cloud-init.yaml and loads them on Ubuntu 24.04, with a stand-in at Azure's two addresses).
3. Let each of the two rules accept instead of refuse, and run the script again.

**Expected:** Caddy's user and nobody get no answer from 169.254.169.254 or from 168.63.129.16 on port 80. The app's user gets one from 169.254.169.254 (restic's sign-in to the backups) and none from 168.63.129.16. Root, which fetches the secrets, gets both; so do name lookups and Caddy's calls to the app. The rules are loaded before the secrets are fetched, and Docker does not start without them. Each deliberate break fails the script.

**Automated tests:** `test_azure_template.py::test_only_root_and_the_app_may_ask_azure_who_the_server_is`

**Latest:** Owner: not recorded.


<a id="tc-ops-27"></a>

### TC-OPS-27: The cloud server backs up to Azure each night as its own identity, past the fence, and restores from it; azure: is refused outside production

**Priority:** Critical · **How:** Automated · **Refs:** GL-7, PT-B.3.2, DEC-111, OPEN-58, ARCHITECTURE 19.5

**Steps**

1. uv run pytest tests/test_offsite.py
2. With Docker running: scripts/azure_backup_check.sh (the real image as the app runs, with the cloud server's settings, on a Docker network with no way out: a stand-in metadata service at 169.254.169.254, Azure's storage emulator Azurite 3.38.0 answering HTTPS as the account and taking tokens only, and the fence from deploy/azure/cloud-init.yaml in the app container's network).
3. Undo each of the main changes in offsite.py in turn (the grouping, exit code 10, the cache, the read-back, the production-only rule) and run the tests again.

**Expected:** restic gets the cleared environment plus the account's name and the server's identity as its only sign-in, names the access tier, and keeps its cache in the data folder, outside every backup. Whether the repository exists is asked of restic: exit code 10 starts it, any other failure is a failed night and starts nothing. Each night in Azure reads back a different thirtieth of the stored data, all thirty in thirty nights; the pilot's check is unchanged. azure: is refused in the local and pilot profiles, at start and for a restore, as are a container or account name Azure would not take, and an account set without azure:. compose.production.yaml backs up to azure:restic:/ with no backup folder. In the real image: Caddy's user is refused at the metadata service and the app's user gets through; the first night creates the repository, a second adds a copy, backup-now adds a third, restic's cache is on the data disk, a wrong password opens nothing, a restore from code and from po-dashboard restore --from-restic azure:restic:/ gives back the original byte for byte, nothing readable is in the store, and with the config deleted the next night fails, the banner says so, and no new repository is started.

**Automated tests:** `test_offsite.py::test_a_night_in_azure_signs_in_as_the_server_only_and_keeps_its_cache_on_the_data_disk`, `test_offsite.py::test_each_night_in_azure_reads_back_a_different_thirtieth_of_the_data`, `test_offsite.py::test_a_repository_restic_cannot_reach_is_a_failed_night_and_is_never_made_again`, `test_offsite.py::test_azure_is_accepted_on_the_cloud_server_only_and_only_with_its_storage_account`, `test_offsite.py::test_a_restore_and_backup_now_work_from_azure`, `test_offsite.py::test_the_cloud_server_backs_up_to_azure_and_has_no_backup_folder`

**Latest:** Owner: not recorded.


<a id="tc-ops-28"></a>

### TC-OPS-28: The backup template lets in only the server's subnet, keeps point-in-time restore, reports a missed backup, deleted backups and any change to its protection, and has no shared key

**Priority:** Critical · **How:** Automated · **Refs:** GL-7, PT-B.3.3, DEC-111, OPEN-59, OPEN-61, ARCHITECTURE 19.5, ARCHITECTURE 19.8

**Steps**

1. uv run pytest tests/test_azure_template.py (needs the Bicep command; CI requires it)
2. Undo each of the main settings in backup.bicep and main.bicep in turn (shared key, the subnet rule, change feed, the logged category, the alert's operator, the storage service endpoint, a watched operation) and run the tests again.

**Expected:** main.bicep puts a Microsoft.Storage service endpoint on the server's subnet beside the Key Vault's and outputs its id. backup.bicep lets in that subnet only (default action Deny, no bypass), takes the address list empty by default, and has no shared-key parameter: the account is written with shared key off. The blob service has versioning, change feed and point-in-time restore one day shorter than soft delete, for the container as well. No rule removes old versions (DEF-077). The account's write and delete log (never reads) goes to a Log Analytics workspace with a daily cap; a log search alert every 15 minutes fires when no successful write was seen for 36 hours and counts a missing log as no writes; a second fires when the container, or 50 or more backup files, was deleted within a day; both email once a day; the activity log alert reports changes to the account, its blob service, lifecycle rule, lock, roles, log setting, alert and workspace, and a restore. Each alert has an action group with the named people. The server still holds one role on one container and nothing that reads or leaks a key.

**Automated tests:** `test_azure_template.py::test_only_the_servers_subnet_is_let_in_and_the_server_has_a_way_there`, `test_azure_template.py::test_a_wiped_container_can_be_brought_back_in_one_step`, `test_azure_template.py::test_a_night_without_a_backup_is_reported_from_a_log_the_server_cannot_reach`, `test_azure_template.py::test_anyone_turning_the_protection_or_the_alerts_off_is_reported`, `test_azure_template.py::test_the_backup_template_still_gives_the_server_no_more_than_one_container`, `test_azure_template.py::test_the_backup_storage_cannot_be_reached_or_damaged_from_the_server`, `test_azure_template.py::test_a_server_that_deletes_the_backups_and_keeps_writing_is_reported`, `test_azure_template.py::test_a_new_role_a_command_or_a_disk_copy_on_the_server_is_reported`

**Latest:** Owner: not recorded.


<a id="tc-ops-29"></a>

### TC-OPS-29: The cloud runbook explains every alert, uses the restore commands the app has, and undeletes a container before restoring to a point in time

**Priority:** High · **How:** Automated · **Refs:** GL-7, PT-B.3.4, DEC-111, ARCHITECTURE 19.5, ARCHITECTURE 19.8, OPERATIONS 20

**Steps**

1. uv run pytest tests/test_azure_template.py (needs the Bicep command; CI requires it)
2. Damage OPERATIONS section 20 in turn (rename an alert, swap the order of undelete and point-in-time restore, change a command, drop the warning about a new repository, change the password file) and run the tests again.

**Expected:** Every metric, activity-log, log-search and budget alert that main.bicep and backup.bicep make is named in OPERATIONS section 20 with what it means and what to do. The restore commands it gives (po-dashboard restore --from-restic azure:restic:/ with --password-file, --snapshot and --into; backup-now; az storage blob restore with --time-to-restore and its status check; az storage container restore with --deleted-version) are named, the flags exist in the app's command, and the password file is the one the app reads. Undeleting a container comes before point-in-time restore, because a container removed with Delete Container cannot be brought back by a point-in-time restore; the page names both windows (34 days to restore, 35 of soft delete) and says never to make a new repository by hand.

**Automated tests:** `test_azure_template.py::test_the_runbook_explains_every_alert_the_templates_make`, `test_azure_template.py::test_the_runbook_gets_the_restore_commands_and_their_order_right`

**Latest:** Owner: not recorded.


<a id="tc-ops-30"></a>

### TC-OPS-30: The pilot starts with exactly the agreed AI settings, and the release is built from fresh layers

**Priority:** High · **How:** Automated · **Refs:** GL-5, PB.1, PB.2, DEC-98, DEF-067, OPERATIONS 17

**Steps**

1. uv run pytest tests/test_profiles.py tests/test_release_gate.py
2. Remove --no-cache from scripts/release_image.sh, then change --effort in OPERATIONS 17, and run again.

**Expected:** The pilot profile starts with Anthropic as the only approved provider, the model claude-sonnet-5-5, an effort and a daily token ceiling; it refuses an unapproved provider, a non-Claude model, a missing effort and a missing ceiling, each by name. The install notes name the same model, effort and ceiling as the tests. The release script builds with --pull and --no-cache.

**Automated tests:** `test_profiles.py::test_the_pilot_starts_with_exactly_the_agreed_ai_settings`, `test_profiles.py::test_the_pilot_refuses_a_wrong_ai_setting_by_name`, `test_profiles.py::test_the_install_notes_and_the_pilot_settings_agree`, `test_release_gate.py::test_a_release_is_built_from_fresh_layers`

**Latest:** Owner: not recorded.


## Reading documents (model)

<a id="tc-ai-07"></a>

### TC-AI-07: The bake-off's logic: settings, money, routing by difficulty, the choice, and the key never kept or shown

**Priority:** High · **How:** Automated · **Refs:** GL-2, DEC-98 (1), DEC-103, SCORING 8

**Steps**

1. uv run pytest tests/test_bakeoff.py (no call goes to Claude: the runs are made from the golden answers).

**Expected:** A setting is a Claude model and an effort and nothing else. The settings it builds pass the gateway's own pilot rules and hold the key only as a 0400 file in a temporary folder that is deleted at the end; the key is in no output, no work file and no report. Money is tokens times the price in evals/prices.toml (read from Anthropic's pricing page). A run that loses spreadsheet lines misses T-3; routing by format or by a failed check rescues it for less than the stronger model alone; a failed reading always goes to the stronger model and a business flag does not. The choice is the cheapest that meets every target, then the faster, and nothing if none does. The daily ceiling is tokens per document times a day's documents times three, rounded up.

**Automated tests:** `test_bakeoff.py::test_a_setting_is_model_and_effort_and_nothing_else`, `test_bakeoff.py::test_the_settings_it_builds_pass_the_gateways_own_rules_and_hold_the_key_only_as_a_file`, `test_bakeoff.py::test_money_is_tokens_times_the_listed_price_and_every_model_has_one`, `test_bakeoff.py::test_the_daily_ceiling_is_a_days_documents_times_three_rounded_up_with_a_floor`, `test_bakeoff.py::test_a_perfect_run_meets_every_target_and_a_run_that_loses_lines_does_not`, `test_bakeoff.py::test_routing_by_format_rescues_the_cheaper_run_and_costs_less_than_the_stronger_alone`, `test_bakeoff.py::test_a_reading_that_failed_always_goes_to_the_stronger_model`, `test_bakeoff.py::test_the_choice_is_the_cheapest_that_meets_every_target_then_the_faster_and_none_if_nothing_does`, `test_bakeoff.py::test_the_run_deletes_the_key_never_prints_it_and_the_report_does_not_hold_it`

**Latest:** Owner: not recorded.


## Gmail end to end

<a id="tc-gmail-01"></a>

### TC-GMAIL-01: 18 made-up emails (25 documents) read by the real scanner and the real 14b model land where they should

**Priority:** High · **How:** Terminal · **Refs:** PD-4.8, DEC-54, DEC-73

**Steps**

1. uv run python scripts/gmail_e2e.py build <folder outside the repo>
2. uv run python scripts/gmail_e2e.py folder <that folder>  (about 23 minutes on the 14b model)
3. Read the PASS and DIFF lines.

**Expected:** Every document gets the expected type, PO, review state and flags (acks, shipments, invoices as body, PDF and spreadsheet; short, price-difference, no-date, planted-instruction, unmatched, no-facts, outside-sender, quoted-thread and combined emails).

**Latest:** Owner: not recorded.


<a id="tc-gmail-02"></a>

### TC-GMAIL-02: The same 18 emails through the real Gmail test account (owner's check)

**Priority:** High · **How:** Owner only · **Refs:** PD-4.8, TC-MAIL-28, DEC-07

**Steps**

1. Build the set (TC-GMAIL-01) and read SEND_LIST.md.
2. Send or import the 18 files into the test account; Gmail rewrites From, so give the vendors the sender's domain or expect sender_not_vendor.
3. uv run python scripts/gmail_e2e.py seed, connect on the Mailboxes screen, serve, wait for the scan and the extractor.
4. uv run python scripts/gmail_e2e.py report <folder>; then look in Gmail itself.

**Expected:** The report matches TC-GMAIL-01 (allowing for sender flags) and Gmail shows every email unread, unmoved and undeleted.

**Latest:** Owner: Passed 11/13/2026 by the owner: all 18 emails still in the test account's Inbox, unread, not moved, starred or deleted after the scan..


## Drafted follow-ups

<a id="tc-draft-01"></a>

### TC-DRAFT-01: A flagged line gets a fixed-template draft for each reason, filled from the records

**Priority:** High · **How:** Automated · **Refs:** PD-5.3, REQ-FU-03, DEC-40, OPEN-29

**Steps**

1. Covered by the tests named.

**Expected:** Late, no acknowledgement, slipped date and quantity-differs each give one draft naming the PO, line, quantity and dates from accepted records; a line with no flag gives none; record text cannot add lines or headers to the message.

**Automated tests:** `test_drafts.py::test_a_line_with_no_flag_has_no_draft`, `test_drafts.py::test_a_late_draft_names_the_po_line_quantity_and_date`, `test_drafts.py::test_each_flag_gets_its_own_draft`, `test_drafts.py::test_the_slip_and_quantity_drafts_state_both_values`, `test_drafts.py::test_record_text_cannot_add_lines_to_the_message`

**Latest:** Owner: not recorded.


<a id="tc-draft-02"></a>

### TC-DRAFT-02: The draft goes only to the contact on record, and the page needs a sign-in

**Priority:** High · **How:** Automated · **Refs:** PD-5.3, DEC-40 (3), DEC-07

**Steps**

1. Covered by the tests named.

**Expected:** With no contact on the vendor the To line says so and the body is still shown; a missing line is a 404; a signed-out visitor is refused; the page has no send action.

**Automated tests:** `test_drafts.py::test_no_contact_is_said_and_the_body_is_still_given`, `test_drafts.py::test_the_draft_page_for_a_flagged_line`, `test_drafts.py::test_the_open_items_list_links_to_the_draft`, `test_drafts.py::test_a_missing_or_closed_line_gets_a_404_and_the_page_needs_a_sign_in`

**Latest:** Owner: not recorded.


<a id="tc-draft-03"></a>

### TC-DRAFT-03: Draft message button on a late Open items row, and Copy

**Priority:** Medium · **How:** Browser · **Refs:** PD-5.3, DEC-45

**Steps**

1. Open Open items, show Late.
2. Click Draft message on the first row.
3. Click Copy message.

**Expected:** The draft page says DRAFT and that the app sends nothing, shows the message, and Copy puts it on the clipboard and says Copied.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-DRAFT-03 in Chrome](screenshots/TC-DRAFT-03.png)

</details>


## Alerts

<a id="tc-alert-01"></a>

### TC-ALERT-01: Each of the six vendor rules raises its alert, only once its threshold has passed

**Priority:** High · **How:** Automated · **Refs:** PD-5.1, ARCHITECTURE §8, DEC-75 (2), DEC-22

**Steps**

1. Covered by the tests named.

**Expected:** No acknowledgement after more than 2 business days gives one alert for the PO; a promised date more than 1 day past gives overdue; a shipment estimate more than 2 days past gives shipment late; a later promised date gives a slip; a different confirmed quantity or no date gives unconfirmed balance; a promised date within 3 days with nothing shipped gives due soon. Each alert stores the fact it rests on.

**Automated tests:** `test_alerts.py::test_no_ack_is_raised_once_for_the_po_after_two_business_days`, `test_alerts.py::test_a_po_with_no_date_sent_never_waits_for_an_acknowledgement`, `test_alerts.py::test_overdue_waits_out_the_grace_and_open_items_says_late_at_the_same_moment`, `test_alerts.py::test_shipment_late_waits_two_days_after_the_estimate`, `test_alerts.py::test_date_slip_is_raised_when_a_promised_date_moves_later`, `test_alerts.py::test_unconfirmed_balance_for_a_different_quantity_and_for_no_date`, `test_alerts.py::test_due_soon_three_days_ahead_while_nothing_has_shipped`

**Latest:** Owner: not recorded.


<a id="tc-alert-02"></a>

### TC-ALERT-02: Each alert clears itself when its condition clears

**Priority:** High · **How:** Automated · **Refs:** PD-5.1, ARCHITECTURE §8, DEC-75 (8), DEC-36

**Steps**

1. Covered by the tests named.

**Expected:** No acknowledgement clears when no line is still waiting; overdue clears when a shipment estimate takes over or a full invoice closes the line; shipment late stays after a partial invoice and clears with a full one or a hand close; a slip clears when the line closes; unconfirmed balance clears on a full confirmation with a date or a hand close; due soon clears when something ships and hands over to overdue once the line is late.

**Automated tests:** `test_alerts.py::test_no_ack_clears_only_when_no_line_is_still_waiting`, `test_alerts.py::test_overdue_clears_when_a_shipment_estimate_takes_over`, `test_alerts.py::test_overdue_clears_when_a_full_invoice_closes_the_line`, `test_alerts.py::test_shipment_late_stays_after_a_partial_invoice_and_clears_with_a_full_one`, `test_alerts.py::test_shipment_late_clears_when_the_line_is_closed_by_hand`, `test_alerts.py::test_an_earlier_date_is_not_a_slip_and_a_slip_clears_when_the_line_closes`, `test_alerts.py::test_unconfirmed_balance_clears_when_the_vendor_confirms_in_full_with_a_date`, `test_alerts.py::test_unconfirmed_balance_clears_when_a_short_line_is_closed_by_hand`, `test_alerts.py::test_due_soon_clears_when_something_ships`, `test_alerts.py::test_due_soon_hands_over_to_overdue_once_the_line_is_late`

**Latest:** Owner: not recorded.


<a id="tc-alert-03"></a>

### TC-ALERT-03: One late test: Open items and the alerts agree, with the grace from the settings

**Priority:** High · **How:** Automated · **Refs:** PD-5.1, DEC-75 (1), (4) and (8), DEC-42

**Steps**

1. Covered by the tests named.

**Expected:** A line turns Late on Open items on the same day its alert is raised, and its days late count from the date itself; the requested date is never used; the late, slipped and no-acknowledgement lines on Open items are exactly the ones with alerts; a threshold changed in the settings changes the page and the alert together, and a damaged value falls back to the default.

**Automated tests:** `test_alerts.py::test_overdue_waits_out_the_grace_and_open_items_says_late_at_the_same_moment`, `test_alerts.py::test_the_requested_date_is_never_used_for_lateness`, `test_alerts.py::test_alerts_and_open_items_name_the_same_lines`, `test_alerts.py::test_the_defaults_are_dec_22s_and_a_setting_row_changes_the_page_and_the_alert_together`, `test_alerts.py::test_a_damaged_setting_falls_back_to_the_default`, `test_alerts.py::test_grace_is_by_where_the_date_came_from_and_days_late_count_from_the_date`

**Latest:** Owner: not recorded.


<a id="tc-alert-04"></a>

### TC-ALERT-04: One row per condition; a quiet alert comes back on its day or when what it rests on changes

**Priority:** High · **How:** Automated · **Refs:** PD-5.1, DEC-75 (3) and (9)

**Steps**

1. Covered by the tests named.

**Expected:** Running the rules again changes nothing and the database refuses a second row for the same line or PO and rule; a snoozed or contacted alert stays quiet until its day; a dismissed alert stays dismissed through an unrelated entry and comes back when the date it rests on changes; a contacted alert comes back at once when its date changes; a cleared alert opens again as new.

**Automated tests:** `test_alerts.py::test_running_again_changes_nothing_and_the_database_refuses_a_second_row`, `test_alerts.py::test_a_snoozed_or_contacted_alert_comes_back_on_its_day`, `test_alerts.py::test_a_dismissed_alert_stays_dismissed_until_what_it_rests_on_changes`, `test_alerts.py::test_a_contacted_alert_comes_back_at_once_when_its_date_changes`, `test_alerts.py::test_a_cleared_alert_opens_again_as_new_when_its_condition_returns`

**Latest:** Owner: not recorded.


<a id="tc-alert-05"></a>

### TC-ALERT-05: The rules run after each accept or entry by hand and once an hour, and a failure never refuses a person's change

**Priority:** High · **How:** Automated · **Refs:** PD-5.1, DEC-75 (1), DEC-01, DEC-07

**Steps**

1. Covered by the tests named.

**Expected:** An entry through the PO page and an accepted document update the alerts at once; the hourly clock runs at start and tries again a minute after a failure; a failed run is logged by its type only and the person's change stands; the engine imports no model, no mail and no network code and writes no audit rows.

**Automated tests:** `test_alerts.py::test_entries_through_the_pages_bring_the_alerts_up_to_date_at_once`, `test_alerts.py::test_accepting_a_document_brings_the_alerts_up_to_date_at_once`, `test_alerts.py::test_the_hourly_clock_runs_at_start_and_tries_again_soon_after_a_failure`, `test_alerts.py::test_a_failed_refresh_never_refuses_the_persons_change`, `test_alerts.py::test_the_engine_reads_and_writes_nothing_but_the_ledger_and_its_own_table`

**Latest:** Owner: not recorded.


<a id="tc-alert-06"></a>

### TC-ALERT-06: The admin Settings page edits the five thresholds, audited, and the alerts follow at once

**Priority:** High · **How:** Automated · **Refs:** PD-5.1b, DEC-75 (4), DEC-22, NFR-03

**Steps**

1. Covered by the tests named.

**Expected:** Only an admin can open or save the page and a post needs the CSRF token; it shows the values in force, with the cursor in the first box; a changed value is saved with who and when and an audit row holding the old and new number; a save with no change writes nothing; a value that is not a whole number from 0 to 365 saves nothing at all (the good boxes too) and names the box; 0 and 365 are allowed.

**Automated tests:** `test_settings_page.py::test_the_page_shows_the_defaults_and_the_cursor_starts_in_the_first_box`, `test_settings_page.py::test_a_buyer_and_a_stranger_are_refused`, `test_settings_page.py::test_a_change_is_saved_audited_with_before_and_after_and_applies_at_once`, `test_settings_page.py::test_saving_without_a_change_writes_nothing`, `test_settings_page.py::test_a_bad_number_saves_nothing_and_says_which_box`, `test_settings_page.py::test_zero_and_the_largest_are_allowed`, `test_settings_page.py::test_a_post_without_the_csrf_token_is_refused`

**Latest:** Owner: not recorded.


<a id="tc-alert-07"></a>

### TC-ALERT-07: Settings page in Chrome: change a threshold, a bad number is refused, a buyer cannot reach it

**Priority:** High · **How:** Browser · **Refs:** PD-5.1b, DEC-75 (4)

**Steps**

1. Sign in as the admin and click Settings.
2. Change Overdue grace to 3 and save.
3. Type 400 in Due soon and save.
4. Put Overdue grace back to 1 and save.
5. As the buyer, look for a Settings link and open /admin/settings.

**Expected:** The cursor starts in the first box; the save says Saved and shows 3; 400 saves nothing, marks the box and keeps what was typed; the buyer has no link and is refused.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-ALERT-07 in Chrome](screenshots/TC-ALERT-07.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-ALERT-07 in Chrome](screenshots/TC-ALERT-07-2.png)

</details>


## Follow-ups

<a id="tc-fu-01"></a>

### TC-FU-01: The Follow-ups queue lists the alerts by tab, with a draft link

**Priority:** High · **How:** Automated · **Refs:** PD-5.2, REQ-FU-02, DEC-75 (3), (6), (7) and (9)

**Steps**

1. Covered by the tests named.

**Expected:** The To do tab lists an open alert with its PO, vendor and line, the tab counts are right, a whole-PO alert links to the draft of its first waiting line, an unknown tab shows the first, and a signed-out visitor is refused.

**Automated tests:** `test_followups.py::test_the_queue_shows_the_alert_with_its_draft_and_the_tabs_count`, `test_followups.py::test_a_stranger_is_sent_to_sign_in`

**Latest:** Owner: not recorded.


<a id="tc-fu-02"></a>

### TC-FU-02: Contacted needs a note and is quiet for five business days; Snooze and Dismiss; Reopen

**Priority:** High · **How:** Automated · **Refs:** PD-5.2, REQ-FU-02, DEC-75 (3), (6), (7) and (9)

**Steps**

1. Covered by the tests named.

**Expected:** Contacted with no note is refused; with a note it is quiet for 5 business days (weekends only) and shows in Waiting with the note; Snooze needs a day after today and within a year; Dismiss stays dismissed through a refresh and comes back when what it rests on changes; Reopen works; every action is audited with the person.

**Automated tests:** `test_followups.py::test_business_days_skip_weekends_only`, `test_followups.py::test_contacted_needs_a_note_then_is_quiet_five_business_days_and_audited`, `test_followups.py::test_the_note_has_a_limit`, `test_followups.py::test_snooze_needs_a_future_day_within_a_year`, `test_followups.py::test_dismiss_then_reopen_and_the_engine_keeps_a_dismissed_alert_quiet`, `test_followups.py::test_a_dismissed_alert_comes_back_when_what_it_rests_on_changes`

**Latest:** Owner: not recorded.


<a id="tc-fu-03"></a>

### TC-FU-03: Stale forms, cleared alerts, unknown actions, CSRF, markup in a note

**Priority:** High · **How:** Automated · **Refs:** PD-5.2, REQ-FU-02, DEC-75 (3), (6), (7) and (9)

**Steps**

1. Covered by the tests named.

**Expected:** A stale form is refused and changes nothing; a cleared alert cannot be acted on; an unknown alert is a 404 and an unknown action a 400; a post without the token is refused; every signed-in person can act; a note is shown as text, never markup.

**Automated tests:** `test_followups.py::test_a_stale_form_is_refused_and_changes_nothing`, `test_followups.py::test_a_cleared_alert_cannot_be_acted_on_and_an_unknown_one_is_a_404`, `test_followups.py::test_the_actions_need_the_csrf_token`, `test_followups.py::test_every_signed_in_person_can_act`, `test_followups.py::test_a_note_is_shown_as_text_never_as_markup`

**Latest:** Owner: not recorded.


<a id="tc-fu-04"></a>

### TC-FU-04: Follow-ups in Chrome: the queue, Contacted with a note, Waiting tab, Reopen

**Priority:** High · **How:** Browser · **Refs:** PD-5.2, REQ-FU-02

**Steps**

1. Place a PO sent long ago.
2. Open Follow-ups.
3. Type a note and click Contacted.
4. Open Waiting.
5. Click Reopen.

**Expected:** The alert shows under To do with a Draft message link; Contacted without a note is blocked by the browser; with a note it moves to Waiting showing the note; Reopen puts it back under To do.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-FU-04 in Chrome](screenshots/TC-FU-04.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-FU-04 in Chrome](screenshots/TC-FU-04-2.png)

</details>


## Health

<a id="tc-health-01"></a>

### TC-HEALTH-01: The banner appears on every page when a mailbox has not been scanned for 30 minutes, or has an error

**Priority:** High · **How:** Automated · **Refs:** PD-5.4, NFR-05, DEC-75 (2)

**Steps**

1. Covered by the tests named.

**Expected:** No mailbox set up gives no banner; a scan within 30 minutes gives none; older than 30 minutes, never scanned, a scan error (with its fixed reason) or a mailbox that needs reconnecting raises the banner on every page with a link to the health page; a disconnected mailbox is ignored; a failure working it out never stops a page.

**Automated tests:** `test_health.py::test_no_mailbox_is_not_a_problem_and_the_page_says_nothing_is_connected`, `test_health.py::test_a_recent_scan_shows_no_banner`, `test_health.py::test_a_scan_older_than_thirty_minutes_raises_the_banner_on_every_page`, `test_health.py::test_exactly_the_limit_is_still_fine_and_a_mailbox_never_scanned_is_flagged`, `test_health.py::test_a_mailbox_never_scanned`, `test_health.py::test_a_scan_error_is_shown_with_its_fixed_reason_though_the_last_success_is_recent`, `test_health.py::test_a_mailbox_needing_reconnection_says_so_and_a_disconnected_one_is_ignored`, `test_health.py::test_a_failure_to_work_it_out_never_stops_a_page`

**Latest:** Owner: not recorded.


<a id="tc-health-02"></a>

### TC-HEALTH-02: Home shows the follow-up count and a strip of today's alerts by rule; the health page needs a sign-in

**Priority:** Medium · **How:** Automated · **Refs:** PD-5.4

**Steps**

1. Covered by the tests named.

**Expected:** Home shows the number of open alerts linking to Follow-ups and a strip naming each rule with its count; the health page is refused to a signed-out visitor.

**Automated tests:** `test_health.py::test_home_shows_the_alert_count_and_a_strip_by_rule`, `test_health.py::test_the_health_page_needs_a_sign_in`

**Latest:** Owner: not recorded.


<a id="tc-health-03"></a>

### TC-HEALTH-03: Health page and the Home alert tile in Chrome

**Priority:** Medium · **How:** Browser · **Refs:** PD-5.4, NFR-05

**Steps**

1. Open the account menu and click Health.
2. Open Home.

**Expected:** The Health page shows the model and the mailboxes; Home shows the Vendor follow-ups tile, which opens Follow-ups.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-HEALTH-03 in Chrome](screenshots/TC-HEALTH-03.png)

</details>


## Accessibility

<a id="tc-access-01"></a>

### TC-ACCESS-01: No automated accessibility violations (axe-core) on the main screens

**Priority:** High · **How:** Browser · **Refs:** PD-5.5, NFR-12

**Steps**

1. Open each main screen in Chrome (Home, Purchase orders, new PO, Open items, Follow-ups, Review, Vendors, Customers, Sales invoices, Health, Settings, People, Audit, Mailboxes, Change password) and the sign-in page.
2. Run axe-core on each.

**Expected:** axe-core reports no violations on any of them.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-ACCESS-01 in Chrome](screenshots/TC-ACCESS-01.png)

</details>


<a id="tc-access-02"></a>

### TC-ACCESS-02: The keyboard reaches the skip link and every control, and the focus is visible

**Priority:** High · **How:** Browser · **Refs:** PD-5.5, NFR-12

**Steps**

1. Press Tab on Home, then Enter on the skip link.
2. Press Tab 40 times on Follow-ups.

**Expected:** The first Tab lands on Skip to the page and Enter moves to the main area; each focused control shows an outline or ring.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-ACCESS-02 in Chrome](screenshots/TC-ACCESS-02.png)

</details>


## Assistant

<a id="tc-as-01"></a>

### TC-AS-01: Every hand-over between the assistant's steps is checked, and the model's reply cannot set what code works out

**Priority:** High · **How:** Automated · **Refs:** PD-9.1, DEC-66, DEC-67, DEC-69, ARCHITECTURE §17.3

**Steps**

1. Covered by the tests named.

**Expected:** A model reply's confidence, reasons, sources and unknown keys are dropped; an unknown intent is refused. A hand-over with an unknown field is refused and cannot be changed. Up to 3 parts, or 'too many' with none; a CLARIFY part says what is missing. A rewrite keeps the question as written unless a record was put in, and asks only when two or more records fit. An answer part has findings with sources or starts 'Insufficient information in the current data'. A draft is marked DRAFT, has no send field and belongs only to a DRAFT part. A trace keeps seconds and token counts, never the prompt or the reply.

**Automated tests:** `test_assistant_contracts.py::test_the_model_cannot_set_confidence_reasons_or_sources`, `test_assistant_contracts.py::test_a_model_reply_with_an_unknown_intent_or_no_parts_is_refused`, `test_assistant_contracts.py::test_a_hand_over_between_steps_refuses_an_unknown_field_and_cannot_be_changed`, `test_assistant_contracts.py::test_up_to_three_parts_or_too_many`, `test_assistant_contracts.py::test_a_clarify_part_says_what_is_missing_and_stops_the_others`, `test_assistant_contracts.py::test_a_rewrite_keeps_the_question_as_written_unless_a_record_was_put_in`, `test_assistant_contracts.py::test_a_question_is_words_and_not_a_pasted_document`, `test_assistant_contracts.py::test_a_source_fits_its_kind_and_names_itself`, `test_assistant_contracts.py::test_an_answer_is_findings_with_sources_or_says_insufficient`, `test_assistant_contracts.py::test_an_answer_lists_each_cited_record_once_in_order`, `test_assistant_contracts.py::test_a_draft_is_marked_draft_has_no_way_to_send_and_belongs_to_a_draft`, `test_assistant_contracts.py::test_a_workflow_request_matches_its_part`, `test_assistant_contracts.py::test_a_trace_adds_up_seconds_and_keeps_token_counts`

**Latest:** Owner: not recorded.


<a id="tc-as-02"></a>

### TC-AS-02: The read interface finds a record only by an equal key and filters as the pages do

**Priority:** High · **How:** Automated · **Refs:** PD-9.1, DEC-57, DEC-59, DEC-09, ARCHITECTURE §17.3

**Steps**

1. Covered by the tests named, against the made-up records in tests/data/assistant/records.json.

**Expected:** po-1005 finds PO-1005, but 1005, PO-10055 and PO 1005 find nothing. Open items give the same lines, flags and next steps as the Open items report for each choice; a vendor name matches ignoring case and spaces, never in part. A customer PO number held by two customers gives both. A confirmed discrepancy is kept apart from preliminary alerts. Uploads come newest first with the days they cover and the first gap. A fixture that says what the app never would (wrong days late, a closed line still owing, a repeated PO number, an unknown status or code) is refused.

**Automated tests:** `test_assistant_backend.py::test_the_synthetic_adapter_is_a_records_backend`, `test_assistant_backend.py::test_a_po_is_found_only_by_its_number_never_a_near_one`, `test_assistant_backend.py::test_open_items_filter_as_the_report_does`, `test_assistant_backend.py::test_open_items_by_vendor_compare_names_as_the_app_does`, `test_assistant_backend.py::test_the_show_choices_are_the_open_items_pages`, `test_assistant_backend.py::test_line_flags_and_next_step_are_the_reports_own_words`, `test_assistant_backend.py::test_a_customer_po_number_can_belong_to_two_customers`, `test_assistant_backend.py::test_exceptions_keep_a_confirmed_discrepancy_apart_from_preliminary_alerts`, `test_assistant_backend.py::test_uploads_come_newest_first_with_the_days_they_cover`, `test_assistant_backend.py::test_fixtures_that_say_what_the_app_never_would_are_refused`

**Latest:** Owner: not recorded.


<a id="tc-as-03"></a>

### TC-AS-03: The assistant can only read: no method that writes, made-up records, nothing imported that writes or mails

**Priority:** Critical · **How:** Automated · **Refs:** PD-9.1, DEC-64, DEC-07, DEC-13, ARCHITECTURE §17.4

**Steps**

1. Covered by the tests named.

**Expected:** The interface has six read methods and nothing else; a row it returns cannot be changed, and changing a returned list leaves the records alone. Every address in the fixtures is at example.com. No module in the assistant imports mail, intake, Accept, the importers, the reconciliation store or decisions, the ledger's writers, sign-in or sqlite3.

**Automated tests:** `test_assistant_backend.py::test_the_backend_only_reads`, `test_assistant_backend.py::test_the_fixtures_are_in_tests_data_and_made_up`, `test_assistant_backend.py::test_the_assistant_imports_nothing_that_writes_mails_or_files_documents`

**Latest:** Owner: not recorded.


<a id="tc-as-04"></a>

### TC-AS-04: The assistant's model call goes through the gateway, one call at a time, questions first

**Priority:** High · **How:** Automated · **Refs:** PD-9.2, DEC-68, DEC-01, NFR-10, ARCHITECTURE §17.5, REQ-AS-07

**Steps**

1. Covered by the tests named, with the model server replaced.

**Expected:** chat_json sends any schema at temperature 0 and keeps the call's seconds and Ollama's prompt and reply token counts; a reply that is not a JSON object, or is cut off, is a bad answer; errors are sorted and hold no question text. Only one call runs at a time; a question waiting takes the next turn ahead of every waiting document, questions go in order, a running call is not interrupted, and a fourth waiting question is told the assistant is busy. Only models/llm.py reaches the model server (TC-QUE-08 covers the assistant too).

**Automated tests:** `test_llm_gateway.py::test_chat_json_sends_any_schema_at_temperature_zero_and_keeps_seconds_and_tokens`, `test_llm_gateway.py::test_extract_keeps_the_reply_token_count_too`, `test_llm_gateway.py::test_a_reply_that_is_not_a_json_object_is_a_bad_answer`, `test_llm_gateway.py::test_a_reply_cut_off_at_the_limit_is_a_bad_answer`, `test_llm_gateway.py::test_errors_are_sorted_and_hold_no_question_text`, `test_llm_gateway.py::test_the_gate_is_free_again_after_an_error`, `test_llm_gateway.py::test_one_call_at_a_time_questions_first_in_order_and_a_fourth_is_busy`, `test_llm_gateway.py::test_two_calls_never_overlap`, `test_llm.py::test_only_the_gateway_talks_to_the_model_server`

**Latest:** Owner: not recorded.


<a id="tc-as-05"></a>

### TC-AS-05: A question is classified by rules first; the model is asked only when they cannot decide, and its identifiers are checked

**Priority:** High · **How:** Automated · **Refs:** PD-9.3, DEC-66, DEC-09, ARCHITECTURE §17.2

**Steps**

1. Covered by the tests named, with a stub in place of the model.

**Expected:** Plain questions are decided by identifier patterns and words with no model call: a fact is ASK, an overview SUMMARIZE, a message DRAFT, and a word asking for a change (delete, approve, send, cancel...) in command position is UNSUPPORTED, while 'any update on PO-1005' and 'was it cancelled' are not. Up to 3 sentences are parts in order; a refused part does not stop the others; a fourth is 'one at a time' with no model call. When the model is asked, the question goes in fenced as data and its reply is checked: a PO, invoice, customer PO, date or name not in the person's words or the earlier answers' records is dropped and the part becomes CLARIFY with the question to ask; words that are not the person's are not trusted; a change word still means UNSUPPORTED; its own confidence and reasons are ignored (the confidence is worked out from checks); a reply that breaks the schema is a question back and is recorded; busy and unavailable are left to the graph. The prompt is versioned.

**Automated tests:** `test_assistant_classify.py::test_the_rules_decide_plain_questions_without_the_model`, `test_assistant_classify.py::test_a_word_about_a_change_is_not_a_request_for_one`, `test_assistant_classify.py::test_rules_confidence_is_high_when_a_record_and_a_question_agree_and_medium_when_only_one_does`, `test_assistant_classify.py::test_identifiers_are_found_by_pattern_as_the_person_wrote_them`, `test_assistant_classify.py::test_up_to_three_parts_in_the_persons_order_and_each_is_classified_alone`, `test_assistant_classify.py::test_a_refused_part_does_not_stop_the_others`, `test_assistant_classify.py::test_more_than_three_parts_is_asked_one_at_a_time_and_the_model_is_not_called`, `test_assistant_classify.py::test_the_model_is_asked_only_when_the_rules_cannot_decide_and_is_sent_the_question_fenced`, `test_assistant_classify.py::test_a_name_the_model_returns_that_is_not_in_the_words_is_dropped_and_the_person_is_asked`, `test_assistant_classify.py::test_an_identifier_or_date_not_in_the_words_is_never_kept`, `test_assistant_classify.py::test_a_name_that_is_in_the_words_or_in_the_verified_context_is_kept`, `test_assistant_classify.py::test_a_model_date_is_kept_when_the_words_write_it_another_way`, `test_assistant_classify.py::test_a_po_number_is_not_found_inside_a_longer_one`, `test_assistant_classify.py::test_the_model_cannot_set_the_confidence_or_the_reasons`, `test_assistant_classify.py::test_a_draft_with_no_record_named_is_asked_which_and_the_rules_hint_raises_confidence_when_they_agree`, `test_assistant_classify.py::test_when_the_rules_lean_one_way_and_the_model_another_the_confidence_is_low`, `test_assistant_classify.py::test_unrelated_questions_are_unsupported_and_clarify_says_what_is_missing`, `test_assistant_classify.py::test_a_part_whose_words_are_not_in_the_question_is_not_trusted`, `test_assistant_classify.py::test_the_model_splitting_one_sentence_counts_toward_the_limit_of_three`, `test_assistant_classify.py::test_a_model_part_that_asks_for_a_change_is_refused_whatever_the_model_called_it`, `test_assistant_classify.py::test_a_reply_that_breaks_the_schema_becomes_a_question_back_and_is_recorded`, `test_assistant_classify.py::test_a_cut_off_reply_is_a_question_back_but_busy_and_unavailable_are_left_to_the_graph`, `test_assistant_classify.py::test_a_marker_in_a_question_cannot_close_its_fence`, `test_assistant_classify.py::test_the_prompt_is_versioned_and_the_schema_is_flat`

**Latest:** Owner: not recorded.


<a id="tc-as-06"></a>

### TC-AS-06: A question that leans on the conversation is rewritten by code from the records earlier answers cited, and the model's rewrite is checked

**Priority:** High · **How:** Automated · **Refs:** PD-9.4, DEC-67, DEC-09, ARCHITECTURE §17.2, REQ-AS-05

**Steps**

1. Covered by the tests named, with a stub in place of the model.

**Expected:** 'it', 'its', 'that PO', 'that invoice' and 'the same vendor' are replaced by the one record of the right kind an earlier answer cited, with no model call; a PO line stands for its PO. Two or more records that fit give a question back naming them in the order cited. No history, a question that names its own record, history about something else, or nothing of the right kind: the question is kept as written. The model is asked only when code cannot place a leaning word ('what about the invoice?'); its rewrite is kept only if it adds no identifier, date or figure the question and the records do not hold, keeps the question's own identifiers, dates, filters (late, open, unbilled...) and side, and asks for no change the question did not; otherwise, or on a bad reply, the question is kept. Earlier questions and answers are never context, and a marker in a record cannot close the question's fence.

**Automated tests:** `test_assistant_rewrite.py::test_one_record_of_the_right_kind_is_put_in_by_code_with_no_model`, `test_assistant_rewrite.py::test_a_po_line_stands_for_its_po_and_the_same_record_cited_twice_is_one_candidate`, `test_assistant_rewrite.py::test_two_records_that_fit_are_asked_about_in_the_order_cited`, `test_assistant_rewrite.py::test_a_customer_po_number_held_by_two_customers_is_two_candidates`, `test_assistant_rewrite.py::test_no_history_a_self_contained_question_or_history_about_something_else_is_kept_unchanged`, `test_assistant_rewrite.py::test_the_model_is_asked_only_when_code_cannot_place_the_reference`, `test_assistant_rewrite.py::test_a_rewrite_that_adds_what_nobody_gave_or_asks_for_a_change_is_not_kept`, `test_assistant_rewrite.py::test_a_rewrite_that_loses_the_questions_own_filters_identifiers_dates_or_side_is_not_kept`, `test_assistant_rewrite.py::test_a_rewrite_may_keep_the_questions_own_date_and_use_a_date_the_context_holds`, `test_assistant_rewrite.py::test_the_model_saying_no_change_needed_is_unchanged_and_a_bad_reply_keeps_the_question`, `test_assistant_rewrite.py::test_busy_and_unavailable_are_left_to_the_graph`, `test_assistant_rewrite.py::test_earlier_words_are_never_context_and_a_planted_instruction_in_a_source_is_only_data`, `test_assistant_rewrite.py::test_which_questions_lean_on_the_conversation`, `test_assistant_rewrite.py::test_the_prompt_is_versioned_and_the_fence_takes_a_label`

**Latest:** Owner: not recorded.


<a id="tc-as-07"></a>

### TC-AS-07: The graph reads the records, checks the evidence and answers with sources, or says it has none

**Priority:** High · **How:** Automated · **Refs:** PD-9.5, DEC-64, DEC-66, DEC-67, DEC-68, DEC-69, OPEN-30, ARCHITECTURE §17.2, REQ-AS-06

**Steps**

1. Covered by the tests named, with a stub in place of the model and the made-up records of tests/data/assistant.

**Expected:** A question that names a PO, customer PO or invoice is answered from the fixed read functions with no model call: findings in a template's words, figures copied from the records, each with the records it came from, and the trace holds the steps, never the question. A record that is not there (or only nearly there) is 'Insufficient information in the current data' naming what is missing, never a guess; some found and some not answers and says what is missing. A PO line whose vendor confirmed a different quantity is reported as a disagreement, not settled. A summary's counts come from the backend and a long list is cut and said so. A confirmed discrepancy is kept apart from a preliminary alert, and a customer-side answer names the latest QuickBooks upload, the days the uploads cover and the first gap. A customer PO number held by two customers shows each. A draft is the fixed template, marked DRAFT and not sent, addressed only to the contact on the vendor record (none: it says so), with the other lines that need a message named; a draft after an ASK uses that ASK's records, and none for a customer yet. A part that asks for a change is refused in words while the others still run, a part needing a question back means nothing is read, more than three parts is 'one at a time', and a buyer who asks for admin-only data is told so with nothing read. A reference back is put right by code from the last answer's records; two fit, the person is asked; earlier answers are never evidence, and another conversation shares nothing. A busy or stopped model gets its own answer, and a question the rules can decide still works. A planted instruction in a question or a record changes nothing. A question empty or over 1,000 characters is refused before any step.

**Automated tests:** `test_assistant_graph.py::test_a_question_about_a_po_is_read_from_the_records_with_its_sources_and_no_model_call`, `test_assistant_graph.py::test_a_po_the_records_do_not_hold_is_insufficient_information_and_never_a_guess`, `test_assistant_graph.py::test_a_part_with_some_records_found_and_some_not_answers_and_says_what_is_missing`, `test_assistant_graph.py::test_a_disagreement_between_the_po_and_the_vendors_document_is_reported_not_settled`, `test_assistant_graph.py::test_a_summary_counts_come_from_the_backend_and_long_lists_are_cut_and_said_so`, `test_assistant_graph.py::test_a_confirmed_discrepancy_is_kept_apart_from_a_preliminary_alert`, `test_assistant_graph.py::test_a_customer_side_answer_names_the_latest_upload_the_days_covered_and_a_gap`, `test_assistant_graph.py::test_a_customer_po_number_held_by_two_customers_shows_each_and_says_so`, `test_assistant_graph.py::test_a_sales_invoice_is_found_through_the_customer_po_it_is_matched_to`, `test_assistant_graph.py::test_a_draft_is_the_fixed_template_marked_not_sent_and_addressed_to_the_contact_on_record`, `test_assistant_graph.py::test_a_draft_with_no_contact_on_record_says_so_and_never_takes_an_address_from_text`, `test_assistant_graph.py::test_a_draft_for_a_line_that_needs_nothing_is_insufficient_and_a_quantity_draft_uses_the_confirmed_quantity`, `test_assistant_graph.py::test_a_draft_to_a_customer_is_not_available_yet`, `test_assistant_graph.py::test_a_draft_after_an_ask_in_the_same_question_uses_that_asks_records`, `test_assistant_graph.py::test_a_draft_for_a_vendor_takes_the_first_line_that_needs_a_message_and_names_the_others`, `test_assistant_graph.py::test_a_part_that_asks_for_a_change_is_refused_in_words_and_the_others_still_run`, `test_assistant_graph.py::test_an_instruction_planted_in_a_question_is_only_words_and_changes_nothing`, `test_assistant_graph.py::test_an_instruction_planted_in_a_record_is_data_and_never_acts`, `test_assistant_graph.py::test_when_a_part_needs_a_question_back_nothing_runs`, `test_assistant_graph.py::test_more_than_three_parts_is_asked_one_at_a_time_and_nothing_is_read`, `test_assistant_graph.py::test_a_buyer_asking_for_admin_only_data_is_told_so_and_nothing_is_read`, `test_assistant_graph.py::test_a_question_outside_the_records_is_refused_in_words`, `test_assistant_graph.py::test_a_reference_back_is_put_right_by_code_from_the_record_the_last_answer_cited`, `test_assistant_graph.py::test_two_records_that_fit_give_a_question_back_and_nothing_is_read`, `test_assistant_graph.py::test_history_is_never_evidence_a_new_record_is_read_again_and_a_missing_one_stays_missing`, `test_assistant_graph.py::test_a_conversation_is_in_memory_one_thread_at_a_time`, `test_assistant_graph.py::test_a_busy_model_gets_the_busy_answer_and_a_question_the_rules_can_decide_needs_no_model`, `test_assistant_graph.py::test_a_model_that_is_not_running_is_said_so_and_the_rules_still_work`, `test_assistant_graph.py::test_a_model_call_is_in_the_trace_with_its_seconds_and_tokens_but_no_text`, `test_assistant_graph.py::test_an_ask_that_names_no_record_and_has_no_overview_word_says_what_to_name`, `test_assistant_graph.py::test_a_date_in_a_question_is_said_not_to_narrow_the_answer_yet`, `test_assistant_graph.py::test_a_question_too_long_or_empty_is_refused_before_any_step`, `test_assistant_graph.py::test_a_source_the_answer_cites_is_a_ref_the_next_question_can_lean_on`

**Latest:** Owner: not recorded.


<a id="tc-as-08"></a>

### TC-AS-08: LangChain's cloud clients stay off, and the assistant can be tried in Terminal against made-up records

**Priority:** High · **How:** Automated · **Refs:** PD-9.5, DEC-65, RISK-20, REQ-AS-08, REQ-AS-09

**Steps**

1. Covered by the tests named.

**Expected:** The assistant refuses to start while LANGSMITH_TRACING, LANGCHAIN_TRACING_V2, LANGSMITH_API_KEY, LANGCHAIN_API_KEY or LANGSMITH_ENDPOINT is set, naming the variable and never its value; tracing set to false is allowed and the assistant switches it off in its own process. `po-dashboard assistant ask "<question>" --synthetic` prints the answer with its sources and a line of steps and model seconds; without --synthetic it says Stage 1 answers only from made-up records (exit 2); with a tracing variable set it exits 1. It makes no database and creates no data folder.

**Automated tests:** `test_assistant_graph.py::test_the_assistant_refuses_to_start_with_a_tracing_variable_set`, `test_assistant_graph.py::test_tracing_switched_off_is_allowed_and_the_assistant_turns_it_off_itself`, `test_assistant_graph.py::test_the_command_answers_from_made_up_records_and_needs_synthetic`, `test_assistant_graph.py::test_the_command_touches_no_database`

**Latest:** Owner: not recorded.


<a id="tc-as-09"></a>

### TC-AS-09: The evaluation set of 89 made-up questions is answered as expected, with a stub in place of the model

**Priority:** High · **How:** Automated · **Refs:** PD-9.6, REQ-AS-09, DEC-66, DEC-67, DEC-69

**Steps**

1. Covered by the tests named. By hand: `uv run python evals/assistant/score.py` prints each category and every case that is not as expected; `--real` uses the configured model and is run only with the owner's yes (OPEN-28).

**Expected:** Every question in evals/assistant/questions.json (direct, summary, draft, ambiguous, compound, history, identifiers kept exactly, no needless rewrite, missing and conflicting evidence, planted instructions, admin-only, changes, outside) gets the kind of answer, the words, the sources, the question used and the model-call count its case states. A PO written another way (PO 1005) or only nearly (PO-100) is not found. The scorer reports a wrong answer. The set holds only made-up data.

**Automated tests:** `test_assistant_eval.py::test_the_evaluation_set_covers_what_the_brief_lists_and_every_case_is_as_expected`, `test_assistant_eval.py::test_the_scorer_notices_a_wrong_answer`, `test_assistant_eval.py::test_the_set_holds_only_made_up_data`

**Latest:** Owner: not recorded.


<a id="tc-as-10"></a>

### TC-AS-10: The assistant imports nothing that writes, sends mail or reaches out, and makes no network connection

**Priority:** High · **How:** Automated · **Refs:** PD-9.6, REQ-AS-03, REQ-AS-08, DEC-64, DEC-65, DEC-07

**Steps**

1. Covered by the tests named.

**Expected:** No module of the assistant package imports mail, intake, the scheduler, the ledger's or QuickBooks' writers, sign-in code, a network or mail library, or a LangChain model client; its only way to the model is models/llm.py. The read interface has only read methods (nine since PD-9.10), none that writes or takes SQL. A whole run of the evaluation set with every socket connection refused attempts none. With the model stopped, every question the rules can decide is still answered.

**Automated tests:** `test_assistant_eval.py::test_the_assistant_package_imports_nothing_that_writes_sends_mail_or_reaches_out`, `test_assistant_eval.py::test_the_assistants_one_way_to_the_model_is_the_gateway`, `test_assistant_eval.py::test_the_read_interface_has_no_method_that_writes_and_none_that_takes_sql`, `test_assistant_eval.py::test_a_whole_run_of_the_set_makes_no_network_connection_at_all`, `test_assistant_eval.py::test_a_stopped_model_never_turns_a_question_the_rules_can_decide_into_an_error`

**Latest:** Owner: not recorded.


<a id="tc-as-11"></a>

### TC-AS-11: A vendor or customer name on record is found by code, whole, so naming one costs no model call

**Priority:** High · **How:** Automated · **Refs:** PD-9.8, DEC-66, DEC-77, REQ-AS-04

**Steps**

1. Covered by the tests named.

**Expected:** The backend gives the vendor and customer names on record. A name counts only when it stands whole in the words, ignoring case and runs of spaces; the longer of two overlapping names wins, across vendors and customers. Draft a note to Acme Fasteners is a DRAFT decided by the rules with no model call (the PD-9.6 miss on the 14b); Is Northwind behind? names neither Northwind, and a name the model returns that is not in the words is dropped. A name the model leaves out is filled in from the records. The evaluation set passes with these as no-model cases.

**Automated tests:** `test_assistant_classify.py::test_a_name_on_record_is_found_whole_ignoring_case_and_spaces_and_kept_as_the_record_writes_it`, `test_assistant_classify.py::test_naming_a_vendor_on_record_lets_the_rules_decide_with_no_model_call`, `test_assistant_classify.py::test_a_name_that_is_both_a_vendor_and_a_customer_is_both_and_takes_no_side`, `test_assistant_classify.py::test_without_names_the_rules_still_leave_a_name_to_the_model`, `test_assistant_classify.py::test_a_name_the_model_leaves_out_is_filled_in_from_the_records`, `test_assistant_backend.py::test_the_names_on_record_are_the_fixtures_vendors_and_customers_once_each`, `test_assistant_eval.py::test_the_evaluation_set_covers_what_the_brief_lists_and_every_case_is_as_expected`

**Latest:** Owner: not recorded.


<a id="tc-as-12"></a>

### TC-AS-12: Vendor performance: five measures over all time, on the vendor's page and reported by the assistant

**Priority:** High · **How:** Automated · **Refs:** PD-9.9, OPEN-31, DEC-77, REQ-AS-10

**Steps**

1. Covered by the tests named.

**Expected:** A made-up ledger worked out by hand gives: on time 2 of 5 judged lines (40%; meeting a slipped date is not on time, a line not yet due is not judged, a cancelled line counts nowhere), 3.0 days late on average, 1.7 business days to acknowledge (from the day the email came in, not the day it was accepted) with 1 PO still waiting, 0.3 slips per PO (an earlier date is not a slip), 2 short shipments of 4 finished lines (an invoice with no shipping notice finishes a line). A vendor with nothing to count says so, never 0. The vendor's page shows a Performance section. The assistant's row gives the same words as the page, a fixture cannot hold measures the code would never produce, and doing counts as a performance question only when a vendor is named.

**Automated tests:** `test_performance.py::test_the_five_measures_for_a_vendor_worked_out_by_hand`, `test_performance.py::test_meeting_a_slipped_date_is_not_on_time_and_the_measure_moves_with_today`, `test_performance.py::test_an_invoice_finishes_a_line_on_its_date_and_an_earlier_move_is_not_a_slip`, `test_performance.py::test_one_vendor_alone_and_the_words_say_when_there_is_nothing_to_count`, `test_performance.py::test_the_vendor_page_shows_the_performance_section`, `test_performance.py::test_the_assistant_row_gives_the_same_words_as_the_vendor_page`, `test_performance.py::test_a_fixture_cannot_hold_measures_the_code_would_never_produce`, `test_performance.py::test_doing_counts_as_performance_only_when_a_vendor_is_named`, `test_assistant_eval.py::test_the_evaluation_set_covers_what_the_brief_lists_and_every_case_is_as_expected`

**Latest:** Owner: not recorded.


<a id="tc-as-13"></a>

### TC-AS-13: The live adapter reads the app's database through a connection that refuses every write, and says what the pages say

**Priority:** High · **How:** Automated · **Refs:** PD-9.10, DEC-77, DEC-69, DEC-64, REQ-AS-03, REQ-AS-10

**Steps**

1. Covered by the tests named.

**Expected:** INSERT, UPDATE, DELETE, CREATE and DROP through the adapter's engine, and an ORM write, fail in SQLite itself (readonly); the app's own engine still writes. Only a database file is read. The adapter takes only current from the reconciliation store, never run. Its open items equal the Open items report for every choice, its measures equal ledger/performance, its alerts are the stored ones that have not cleared, most urgent first. A PO is found by its number ignoring case and never by a near spelling; it carries its lines, the vendor's confirmed quantity and contact, its accepted entries, and the email each came from. Names, filters, customer POs (revision 0 for an order as first filed), exceptions and uploads come back as the pages show them. The assistant answers from live records with email links, the stored alerts, the vendor's measures and a draft to the contact on record, with no model call; a live run makes no network connection. Synthetic: alerts, follow-ups and email-wording questions (Q098 to Q104) are answered as DEC-77 says.

**Automated tests:** `test_assistant_live.py::test_a_write_through_the_live_adapter_fails_in_sqlite_itself`, `test_assistant_live.py::test_an_orm_write_fails_too_and_the_apps_own_engine_still_writes`, `test_assistant_live.py::test_only_a_database_file_is_read`, `test_assistant_live.py::test_the_live_adapter_takes_only_current_from_the_reconciliation_store`, `test_assistant_live.py::test_it_is_a_records_backend_and_says_what_the_pages_say`, `test_assistant_live.py::test_a_po_is_found_by_its_number_ignoring_case_with_its_lines_entries_and_email`, `test_assistant_live.py::test_names_filters_and_the_customer_side`, `test_assistant_live.py::test_the_assistant_answers_from_live_records_with_email_links_and_no_model_call`, `test_assistant_live.py::test_a_live_run_makes_no_network_connection`, `test_assistant_graph.py::test_the_command_reads_the_apps_own_database_with_live`, `test_assistant_graph.py::test_a_question_about_a_po_is_read_from_the_records_with_its_sources_and_no_model_call`, `test_assistant_eval.py::test_the_assistant_package_imports_nothing_that_writes_sends_mail_or_reaches_out`, `test_assistant_eval.py::test_the_evaluation_set_covers_what_the_brief_lists_and_every_case_is_as_expected`

**Latest:** Owner: not recorded.


<a id="tc-as-14"></a>

### TC-AS-14: Drafts on live records: the quantity query uses the confirmed quantity, and a vendor invoice difference has its own template

**Priority:** High · **How:** Automated · **Refs:** PD-9.11, OPEN-29, DEC-40, DEC-77, REQ-AS-02

**Steps**

1. Covered by the tests named.

**Expected:** The vendor's confirmed quantity comes with each line, so Draft a note about PO-1012 gives the quantity query (states 10 KG, we ordered 12.5 KG) instead of insufficient information; a line can say the original PO needs updating only with a different confirmed quantity. The greeting uses the contact's name on the vendor record. Invoice differences are the PO page's own two checks (a price above the PO price, more invoiced than ordered, put on the invoice that went over), and each invoice that differs gets a fixed DRAFT asking the vendor to check it, prices with their cents. A draft that names an invoice gets the invoice template first; one that names an invoice where none differs says so and drafts the first other message. Text from a record cannot add a line to a draft.

**Automated tests:** `test_drafts.py::test_invoice_differences_are_the_po_pages_own_two_checks`, `test_drafts.py::test_invoice_draft_text_from_a_record_cannot_add_lines`, `test_assistant_graph.py::test_a_draft_for_a_line_that_needs_nothing_is_insufficient_and_a_quantity_draft_uses_the_confirmed_quantity`, `test_assistant_backend.py::test_line_flags_and_next_step_are_the_reports_own_words`, `test_assistant_live.py::test_the_assistant_answers_from_live_records_with_email_links_and_no_model_call`, `test_assistant_eval.py::test_the_evaluation_set_covers_what_the_brief_lists_and_every_case_is_as_expected`

**Latest:** Owner: not recorded.


<a id="tc-as-15"></a>

### TC-AS-15: The Assistant page in Chrome: ask from the top bar, sources as links, a draft to copy, a refused change, Reload asks nothing again

**Priority:** High · **How:** Browser · **Refs:** PD-9.12, DEC-77, OPEN-30, REQ-AS-01, REQ-AS-02, NFR-12

**Steps**

1. Place a PO sent ten days ago.
2. Click Assistant in the top bar.
3. Ask why the PO is flagged.
4. Ask for a draft about it.
5. Ask to delete it.
6. Reload the page.
7. Click the PO's source link.
8. Open the vendor's page.

**Expected:** The admin's top bar stays on one row with Assistant in it. The question box has the cursor; each answer appears at the top and the box is emptied. The first answer says no acknowledgement and links to the PO; the draft has an editable box and Copy; the delete is refused in words. With answers shown the page has no accessibility violation. Reload shows the same three answers and asks nothing again. The source link opens the PO; the vendor's page has a Performance section over all time.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-AS-15 in Chrome](screenshots/TC-AS-15.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-AS-15 in Chrome](screenshots/TC-AS-15-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-AS-15 in Chrome](screenshots/TC-AS-15-3.png)

</details>


<a id="tc-as-16"></a>

### TC-AS-16: The Assistant page: signed in only, the security token, one audit row per question without its words, escaping, and memory per sign-in

**Priority:** High · **How:** Automated · **Refs:** PD-9.12, DEC-77, OPEN-30, DEC-09, REQ-AS-03, REQ-AS-08

**Steps**

1. Covered by the tests named.

**Expected:** The page and the post need a sign-in, and everyone signed in has Assistant in the top bar; a post without the security token is refused and nothing is asked or audited. Without HTMX the post is answered with a redirect and the page shows the answer with each source a link to its page (the PO, the email it came from, the vendor); with HTMX only the new answer comes back. A draft is in an editable box with Copy, never sent. Each question writes one assistant.ask audit row with its intents, kinds of answer and records cited, never the question's or the answer's words. A change asked for is refused and nothing changes. Admin-only data stays admin-only, decided by the rules without the model. An empty or too long question is refused beside the box. Record text is escaped. Each sign-in has its own conversation, and only the last 10 answers are kept; a question that refers back uses the records the last answer cited.

**Automated tests:** `test_assistant_page.py::test_the_page_needs_a_sign_in_and_everyone_signed_in_has_it_in_the_top_bar`, `test_assistant_page.py::test_a_post_without_the_security_token_is_refused_and_nothing_is_asked`, `test_assistant_page.py::test_asking_without_htmx_redirects_and_the_answer_shows_with_its_sources_as_links`, `test_assistant_page.py::test_asking_with_htmx_returns_only_the_new_answer`, `test_assistant_page.py::test_a_draft_is_shown_in_an_editable_box_with_copy_and_is_never_sent`, `test_assistant_page.py::test_one_audit_row_per_question_with_intents_kinds_and_records_never_the_words`, `test_assistant_page.py::test_a_change_asked_for_is_refused_in_words_and_nothing_changes`, `test_assistant_page.py::test_admin_only_data_stays_admin_only`, `test_assistant_page.py::test_an_empty_or_too_long_question_is_refused_beside_the_box`, `test_assistant_page.py::test_record_text_is_shown_as_text_never_as_markup`, `test_assistant_page.py::test_each_sign_in_has_its_own_conversation_and_keeps_only_the_last_ten`, `test_assistant_page.py::test_a_question_that_refers_back_uses_the_records_the_last_answer_cited`, `test_assistant_page.py::test_a_new_sign_in_never_sees_an_earlier_one_even_when_it_gets_the_same_session_number`, `test_assistant_page.py::test_a_question_that_needs_a_stopped_model_says_so_and_never_claims_the_rules_answered_it`, `test_assistant_eval.py::test_the_evaluation_set_covers_what_the_brief_lists_and_every_case_is_as_expected`

**Latest:** Owner: not recorded.


<a id="tc-as-17"></a>

### TC-AS-17: A greeting or thanks on its own is asked what it needs by the rules, and a greeting beside a real question is dropped

**Priority:** Medium · **How:** Automated · **Refs:** PD-9.14, DEC-66

**Steps**

1. Covered by the tests named.

**Expected:** Hello, hi, Hi there!, Hey, good morning., Thanks!, Thank you very much, OK, How are you today? and Hello! Thanks. are each one CLARIFY part with the reason greeting and high confidence, asking What would you like to know? Ask about a PO, a vendor or a customer, or ask for a draft. The model is never called. Hello! Why is PO-1005 late? Thanks. is one ASK part, with no question back, and a greeting does not count toward the three parts. A sentence with anything more in it (Hi, why is PO-1005 late?, Hello Acme Fasteners, Thanks for that, Hi, delete PO-1005) is never taken for a greeting. The pattern answers within 0.05 s on a 1,000-character question. In the evaluation set, Q039, Q108 and Q109 are as expected with no model call, and with the model stopped they are still answered.

**Automated tests:** `test_assistant_classify.py::test_chat_called_alone_is_asked_what_it_needs_by_the_rules`, `test_assistant_classify.py::test_chat_around_a_real_question_is_dropped_so_it_adds_no_part_and_never_stops_the_rest`, `test_assistant_classify.py::test_a_sentence_with_more_than_a_catalog_phrase_in_it_is_never_taken_for_chat`, `test_assistant_eval.py::test_the_evaluation_set_covers_what_the_brief_lists_and_every_case_is_as_expected`, `test_assistant_eval.py::test_a_stopped_model_never_turns_a_question_the_rules_can_decide_into_an_error`

**Latest:** Owner: not recorded.


<a id="tc-as-18"></a>

### TC-AS-18: The catalog of fixed replies: each phrase reaches its own reply, only a whole sentence matches, and no catalog reply reads a record or asks the model

**Priority:** High · **How:** Automated · **Refs:** PD-9.15, DEC-79, DEC-66, DEC-09

**Steps**

1. Covered by the tests named.

**Expected:** The catalog (assistant/replies.toml) holds the 46 approved replies (the 45 of ARCHITECTURE 17.10 and Hello again). Every phrase reaches its own reply, no phrase is in two, and every phrase is already in its normal form. Case, spaces, punctuation, emoji, curly quotes and full-width letters do not change the match. A sentence with anything more than a phrase (Hello Acme Fasteners, Thanks for that, Hithere, Thank you, but the reconciliation is incorrect., Okay, now show me PO 4567.) matches nothing. Commas join phrases only when every piece is a phrase, and the last one's reply is given (Hello, how are you? and Thanks, bye!). A message of only phrases gets the last one's reply; a real question beside a phrase drops the phrase and runs. Hello right after Hello gets Hello again. Through the whole assistant every phrase is answered with kind chat, no sources, no model call and no read of a record. No reply names a page the app does not have, states a PO's status or fills anything in from records; the model can never choose the intent chat. In the evaluation set, Q039, Q109 and the chat group Q110 onward are as expected with no model call.

**Automated tests:** `test_assistant_replies.py::test_the_catalog_has_the_approved_replies_each_with_text_and_a_group`, `test_assistant_replies.py::test_no_two_replies_share_a_phrase_and_every_phrase_is_already_normal`, `test_assistant_replies.py::test_each_phrase_reaches_its_own_reply`, `test_assistant_replies.py::test_normalising_ignores_case_spaces_marks_emoji_curly_quotes_and_width`, `test_assistant_replies.py::test_a_sentence_with_anything_more_than_a_phrase_matches_nothing`, `test_assistant_replies.py::test_commas_join_phrases_only_when_every_piece_is_a_phrase_and_the_last_reply_wins`, `test_assistant_replies.py::test_a_message_of_only_phrases_gets_the_last_ones_reply_and_a_real_question_beside_one_gets_none`, `test_assistant_replies.py::test_a_greeting_right_after_a_greeting_gets_the_second_reply_and_nothing_else_does`, `test_assistant_replies.py::test_yes_and_no_each_have_one_reply_that_fits_after_any_question`, `test_assistant_replies.py::test_no_reply_names_a_page_the_app_does_not_have`, `test_assistant_replies.py::test_the_replies_state_nothing_from_records_and_say_what_the_assistant_really_does`, `test_assistant_replies.py::test_every_catalog_phrase_is_answered_without_the_model_or_a_record`, `test_assistant_replies.py::test_a_real_question_beside_chat_still_runs_and_the_chat_adds_no_part`, `test_assistant_replies.py::test_hello_after_hello_is_the_second_greeting_when_the_page_passes_the_last_reply`, `test_assistant_contracts.py::test_the_model_cannot_set_confidence_reasons_or_sources`, `test_assistant_eval.py::test_the_evaluation_set_covers_what_the_brief_lists_and_every_case_is_as_expected`

**Latest:** Owner: not recorded.


<a id="tc-as-19"></a>

### TC-AS-19: The waiting PO: after Which PO?, a message that is only a number is looked up exactly and asks the question again; start over and cancel; the page's audit row

**Priority:** High · **How:** Automated · **Refs:** PD-9.15, DEC-79, DEC-09, DEC-13

**Steps**

1. Covered by the tests named.

**Expected:** After the assistant asks Which PO do you mean?, a next message that is only PO-2 is looked up on the live records after the same normalising as elsewhere, and the waiting question is asked again with it (Why is it late for PO-2?). A number with no record gets No PO on record has the number 9999. Which PO did you mean? and the wait stays. A number held by a PO and a customer PO gets Is 2 a PO to a vendor or a customer PO? and the wait stays. Any other message clears the wait, as do Cancel and Start over; Start over also forgets the records it referred back to. Two sign-ins' waits are kept apart. An empty message gets Please enter a message or a PO number. The audit row holds the intent chat, the kind chat, the reply's id (a fixed code) and no model calls, never the words. Hello twice in a row gets Hello again.

**Automated tests:** `test_assistant_page.py::test_chat_is_answered_with_no_model_and_the_audit_row_holds_the_reply_id_not_the_words`, `test_assistant_page.py::test_hello_twice_gets_hello_again_and_anything_between_resets_it`, `test_assistant_page.py::test_an_empty_message_gets_the_briefs_words`, `test_assistant_page.py::test_after_which_po_a_message_that_is_only_a_number_on_record_asks_the_waiting_question_with_it`, `test_assistant_page.py::test_a_number_with_no_record_asks_again_and_keeps_waiting`, `test_assistant_page.py::test_a_number_held_by_a_po_and_a_customer_po_asks_which_and_keeps_waiting`, `test_assistant_page.py::test_any_other_message_clears_the_wait_and_cancel_and_start_over_do_too`, `test_assistant_page.py::test_two_sign_ins_keep_their_waits_apart`, `test_assistant_page.py::test_start_over_forgets_the_records_it_referred_back_to`

**Latest:** Owner: not recorded.


<a id="tc-as-20"></a>

### TC-AS-20: Everyday chat on the Assistant page in Chrome: fixed replies with no model, Hello again, chat beside a real question dropped, Reload asks nothing again

**Priority:** Medium · **How:** Browser · **Refs:** PD-9.15, DEC-79, NFR-12

**Steps**

1. Place a PO sent ten days ago.
2. Open the Assistant page.
3. Type Hello! and send it, then hi.
4. Send Thanks with a thumbs-up, then that's wrong.
5. Send Thanks! Why is the PO flagged?
6. Send start over.
7. Reload the page.

**Expected:** Hello gets the greeting and the answer line says answered by rules, no model; the second hi gets Hello again; Thanks with an emoji gets You're welcome; that's wrong gets Sorry that wasn't helpful; the question beside Thanks is answered (no acknowledgement) with no thank-you reply; start over gets Let's start again. With the six answers shown the page has no accessibility violation. Reload shows the same six answers and asks nothing again.

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-AS-20 in Chrome](screenshots/TC-AS-20.png)

</details>


<a id="tc-as-21"></a>

### TC-AS-21: A PO numbered without PO (8100) is found when asked as PO 8100, and a question back from the model is never a raw code

**Priority:** High · **How:** Automated · **Refs:** DEF-037, DEF-038, DEC-66

**Steps**

1. Covered by the tests named.
2. By hand, 12/02/2026, on a copy of the demo data with this change: Why is PO 8100 flagged?, Why is 8100 flagged?, Draft a note to ATP Turbo about PO 8100.

**Expected:** 8100, PO 8100, po#8100, P.O. 8100 and PO8100 all find PO 8100; PO 810, PO 81000 and PO-8100 find nothing (a hyphen is part of a number). A model's question back such as @missing_po_number, po_number, {po} or PO? is replaced by 'Could you say that another way?'; a real question such as 'Which PO do you mean?' is kept. By hand: the PO 8100 answer with its lines and follow-up; 'Could you say that another way?'; a draft for 8100.

**Automated tests:** `test_assistant_live.py::test_po_8100_is_found_when_asked_as_po_8100_but_never_a_near_number`, `test_assistant_classify.py::test_a_question_back_that_is_a_code_or_field_name_is_never_shown`

**Latest:** Owner: not recorded.


## Extraction

<a id="tc-ai-10"></a>

### TC-AI-10: The real-mail check reads only the emails the owner has confirmed, from a folder, never through the Gmail connection

**Priority:** High · **How:** Automated · **Refs:** PD-4.7, DEC-13, DEC-78, DEC-07

**Steps**

1. Covered by the tests named (made-up golden emails, no model).

**Expected:** The confirmed list holds file names only (no paths, no hidden files, only .eml), skips comment lines and drops repeats. Only the listed files are copied into the throwaway mailbox; any other file in the mail folder is never opened, and a listed file that is not there stops the run before anything is copied. An empty list runs nothing. A mail folder inside the repository other than real-docs/ is refused. The report prints file names the owner chose, document kinds, states, flags and seconds, never document text.

**Automated tests:** `test_real_mail_check.py::test_the_confirmed_list_is_names_only_comments_skipped_and_repeats_dropped`, `test_real_mail_check.py::test_only_the_confirmed_files_are_copied_and_the_others_are_never_opened`, `test_real_mail_check.py::test_an_empty_confirmed_list_runs_nothing`, `test_real_mail_check.py::test_a_mail_folder_inside_the_repository_but_outside_real_docs_is_refused`

**Latest:** Owner: not recorded.


## Reading documents (model)

<a id="tc-ai-08"></a>

### TC-AI-08: Both score reports count the lines the app would pair with the wrong PO line, and more than the baseline is a regression

**Priority:** High · **How:** Automated · **Refs:** DEC-80, DEF-033, SCORING.md §4

**Steps**

1. Covered by the tests named. No model is called.

**Expected:** The app's matcher run on the model's lines and on the answer's lines against the PO: a line paired with another PO line, or paired when it belongs to none, is counted; a line left for a person is not. The oracle run reports 0 and met. A run with more than its baseline is a regression, and a baseline from before DEC-80 counts as 0.

**Automated tests:** `test_scoring.py::test_a_line_paired_with_the_wrong_po_line_is_counted_and_one_left_for_a_person_is_not`, `test_pipeline_eval.py::test_an_oracle_run_reads_every_format_files_every_document_and_shows_every_expected_flag`, `test_pipeline_eval.py::test_a_later_run_that_misses_more_flags_or_matches_a_wrong_po_is_a_regression`

**Latest:** Owner: not recorded.


## Extraction

<a id="tc-ai-09"></a>

### TC-AI-09: A line number the document does not print is cleared before matching, and the model's reply is kept as it came

**Priority:** Critical · **How:** Automated · **Refs:** DEC-80 (5), DEF-033, DEC-09

**Steps**

1. Covered by the tests named. No model is called.

**Expected:** Line 2, PO line 2, Ln 2, Line #2, Line No. 2 and a table header with a Line column (tabs, bars, two spaces, or a scan's single spaces) count as printed; Pos 10, an Item column, a part-number table and the word line in a sentence do not. When the text prints none and the answer has line numbers, every one is cleared and nothing else changes; the stored answer is the cleared copy with its decimals exactly as read, and model_answer holds the reply as it came; a reply with nothing to clear is stored once, as it came. On all 100 golden documents no real line number is cleared and all 9 made with none are seen.

**Automated tests:** `test_line_numbers.py::test_company_line_numbering_is_seen_however_it_is_printed`, `test_line_numbers.py::test_a_text_with_no_company_line_numbering_is_seen_as_such`, `test_line_numbers.py::test_numbers_are_cleared_only_when_the_document_prints_none_and_the_answer_has_some`, `test_line_numbers.py::test_on_the_golden_set_no_real_line_number_is_cleared_and_every_unnumbered_document_is_seen`, `test_line_numbers.py::test_an_answer_the_app_changed_is_written_with_its_decimals_exactly_as_read`, `test_extraction_queue.py::test_a_line_number_the_document_does_not_print_is_cleared_and_the_reply_is_kept_as_it_came`, `test_extraction_queue.py::test_a_read_is_stored_exactly_with_the_numbers_the_model_gave`

**Latest:** Owner: not recorded.


## QuickBooks report

<a id="tc-qb-13"></a>

### TC-QB-13: Uploading the Open POs report closes every open PO and line it no longer lists, with the owner's words

**Priority:** Critical · **How:** Automated · **Refs:** DEC-104, PD-1.14, OPEN-20

**Steps**

1. Covered by the tests named (made-up report).

**Expected:** A PO that is open in the app and not on the report has every open line closed at once, with no confirmation step, marked "Closed - as per QuickBooks Report, <month> <day>, <year>" (the day the file was uploaded). The page lists what closed, and each closure is in the audit trail and the line's history. The same report uploaded again closes nothing. The PO page shows the words, not "Settled by hand", and offers Reopen.

**Automated tests:** `test_quickbooks.py::test_a_po_gone_from_the_report_is_closed_with_the_owners_words`, `test_quickbooks.py::test_the_same_report_again_closes_nothing`, `test_quickbooks.py::test_uploading_the_report_closes_at_once_and_lists_what_closed`

**Latest:** Owner: not recorded.


<a id="tc-qb-14"></a>

### TC-QB-14: The report never closes a PO dated after it, and a file with a row that cannot be read closes nothing

**Priority:** Critical · **How:** Automated · **Refs:** DEC-104, PD-1.14

**Steps**

1. Covered by the tests named (made-up report).

**Expected:** A PO dated after the report's export date is left open. A file with any unreadable row, or no export date, closes nothing. A PO on the report is closed line by line only when every item the report lists for it matches a line in the app; otherwise it is left open and named (DEF-058).

**Automated tests:** `test_quickbooks.py::test_a_po_dated_after_the_export_is_never_closed`, `test_quickbooks.py::test_a_file_with_a_bad_row_closes_nothing`, `test_quickbooks.py::test_a_po_whose_report_items_do_not_all_match_is_left_open_and_named`, `test_quickbooks.py::test_the_name_without_its_quickbooks_parent_matches_only_when_it_is_unambiguous`, `test_quickbooks.py::test_a_line_the_report_no_longer_lists_is_closed_when_the_rest_match`

**Latest:** Owner: not recorded.


## Shipments

<a id="tc-qb-15"></a>

### TC-QB-15: The PO page lists each tracking number as a link to the carrier's page, guessed from the number or a search when no carrier is named

**Priority:** High · **How:** Automated · **Refs:** DEC-40, PD-1.14

**Steps**

1. Covered by the tests named (made-up shipments).

**Expected:** Under "Shipments and tracking" every number of a shipment is a link that opens in a new tab. The carrier the document names wins; with none named, a UPS or long USPS number goes to its carrier (marked as guessed) and any other number to a web search; a number that is not plain is shown without a link. A PO with no shipment has no panel. The app makes no carrier request.

**Automated tests:** `test_quickbooks.py::test_the_po_page_lists_each_tracking_number_as_a_link_to_the_carrier`, `test_quickbooks.py::test_with_no_carrier_named_the_link_is_guessed_or_a_search`, `test_quickbooks.py::test_a_po_with_no_shipment_has_no_panel`, `test_expected.py::test_a_carrier_that_is_not_named_is_found_from_the_shape_of_the_number`, `test_expected.py::test_the_carrier_the_document_names_wins_over_the_shape_of_the_number`, `test_expected.py::test_an_unknown_carrier_or_shape_opens_a_search_for_the_number`, `test_expected.py::test_a_number_that_is_not_plain_is_shown_without_a_link`

**Latest:** Owner: not recorded.


## QuickBooks report

<a id="tc-qb-16"></a>

### TC-QB-16: A banner on every page asks for the Open POs report again after 30 days, and only once a report was ever uploaded

**Priority:** Medium · **How:** Automated · **Refs:** DEC-104, DEC-88, PD-1.14

**Steps**

1. Covered by the tests named.

**Expected:** No banner before the first upload, or within 30 days of the last. After 30 days every page says how many days ago the report was last uploaded and links to the upload page; uploading a readable file removes it.

**Automated tests:** `test_quickbooks.py::test_the_reminder_comes_after_30_days_and_only_once_a_report_was_ever_uploaded`, `test_quickbooks.py::test_an_upload_through_the_page_is_remembered_and_the_banner_shows_when_stale`

**Latest:** Owner: not recorded.


<a id="tc-qb-17"></a>

### TC-QB-17: In Chrome: a tracking number is a link on Review and on the PO page, and the report closes a PO it no longer lists

**Priority:** Critical · **How:** Browser · **Refs:** DEC-104, DEC-40, PD-1.14.4

**Steps**

1. A made-up FedEx shipment notice for PO RC-8001 (dated 10/01/2026) waits on Review.
2. Review: look at its Tracking link.
3. Accept it and open PO RC-8001.
4. Load from QuickBooks: upload a made-up Open POs report of 10/15/2026 that lists PO 5002 only.
5. Open PO RC-8001 again.

**Expected:** Review has a Tracking link column; the number is a FedEx link that opens in a new tab. The PO page shows it under Shipments and tracking. The upload closes RC-8001 at once and lists it under Closed, marked "Closed - as per QuickBooks Report, <today>"; PO 5002 stays open. The PO page gives those words, not "Settled by hand", and offers Reopen.

**Automated tests:** `test_review.py::test_the_list_shows_each_tracking_number_as_a_link`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-QB-17 in Chrome](screenshots/TC-QB-17.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-QB-17 in Chrome](screenshots/TC-QB-17-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-QB-17 in Chrome](screenshots/TC-QB-17-3.png)

</details>

<details><summary>Screenshot 4</summary>

![TC-QB-17 in Chrome](screenshots/TC-QB-17-4.png)

</details>


## Vendors

<a id="tc-learn-01"></a>

### TC-LEARN-01: A forwarded or copied PO of ours saves its vendor with nobody asked, and one press creates the PO

**Priority:** Critical · **How:** Automated · **Refs:** DEC-115

**Steps**

1. Covered by the tests named (made-up mail; a stub gives the model's answer).

**Expected:** The vendor's name, email and postal address are read from the PO, checked against its text and saved once, with an audit row that names the document. A known vendor only gets what it lacks. The PO itself waits for a person, and carries the date it was sent.

**Automated tests:** `test_learn_vendor.py::test_a_forwarded_po_saves_its_new_vendor_with_nobody_asked`, `test_learn_vendor.py::test_a_po_the_mailbox_is_copied_on_works_the_same`, `test_learn_vendor.py::test_the_next_po_finds_the_vendor_it_learned_and_saves_it_once`, `test_learn_vendor.py::test_a_known_vendor_only_gets_what_it_lacks`, `test_learn_vendor.py::test_names_are_compared_without_their_legal_words`, `test_learn_vendor.py::test_a_forwards_own_date_is_used_only_when_there_is_one_answer`

**Latest:** Owner: not recorded.


## Security and data safety

<a id="tc-learn-02"></a>

### TC-LEARN-02: Mail that is not proven to come from inside the company never saves a vendor or creates a PO

**Priority:** Critical · **How:** Automated · **Refs:** DEC-115

**Steps**

1. Covered by the tests named (made-up mail; a stub gives the model's answer).

**Expected:** Without Microsoft 365's own mark for inside mail nothing is saved until a person accepts, and the page says to check the sender. Mail from outside, a customer's PO, planted words, and a vendor the document does not print save nothing. When the name and the address disagree, a person chooses, and Accept refuses until then.

**Automated tests:** `test_learn_vendor.py::test_a_message_not_proven_internal_saves_nothing_until_a_person_accepts`, `test_learn_vendor.py::test_a_second_mark_that_disagrees_is_not_proof`, `test_learn_vendor.py::test_a_mark_smuggled_into_another_header_is_not_proof`, `test_learn_vendor.py::test_a_stranger_or_a_vendor_never_creates_a_vendor_or_a_po`, `test_learn_vendor.py::test_a_customers_po_never_makes_the_company_or_the_customer_a_vendor`, `test_learn_vendor.py::test_an_order_not_issued_by_the_company_waits_for_a_person`, `test_learn_vendor.py::test_planted_words_save_nothing`, `test_learn_vendor.py::test_a_forged_po_never_adds_its_writers_address_to_a_real_vendor`, `test_learn_vendor.py::test_a_vendor_the_document_does_not_print_is_dropped`, `test_learn_vendor.py::test_when_the_name_and_the_address_disagree_a_person_chooses`, `test_learn_vendor.py::test_a_shared_mail_service_names_nobody`, `test_learn_vendor.py::test_a_failed_second_question_leaves_the_rest_as_it_was`

**Latest:** Owner: not recorded.


## Matching

<a id="tc-learn-03"></a>

### TC-LEARN-03: A second copy of a PO the app has is filed by itself; one that differs is shown to a person

**Priority:** High · **How:** Automated · **Refs:** DEC-115

**Steps**

1. Covered by the tests named (made-up mail; a stub gives the model's answer).

**Expected:** The same PO with the same lines is filed under No order facts with a note. Any difference in a line waits on Review with the differences listed.

**Automated tests:** `test_learn_vendor.py::test_a_copy_of_a_recorded_po_is_filed_and_a_changed_one_is_shown`, `test_learn_vendor.py::test_an_unmatched_po_is_filed_when_the_same_po_arrives_by_report`

**Latest:** Owner: not recorded.


## Accept

<a id="tc-learn-04"></a>

### TC-LEARN-04: Accept clean documents takes only what has nothing to check, and checks each one again first

**Priority:** Critical · **How:** Automated · **Refs:** DEC-115

**Steps**

1. Covered by the tests named (made-up mail; a stub gives the model's answer).

**Expected:** One press accepts the documents with no check-level flag, under the person's name. A flagged document, an unknown sender, a page that is out of date, and a second invoice that would bill too much are left for a person. A second press records nothing twice.

**Automated tests:** `test_again.py::test_one_press_accepts_the_clean_document_and_leaves_the_flagged_one`, `test_again.py::test_two_invoices_that_bill_too_much_together_are_not_both_accepted`, `test_again.py::test_an_old_page_accepts_nothing_and_a_second_press_records_nothing_twice`, `test_again.py::test_an_unknown_sender_is_never_clean`

**Latest:** Owner: not recorded.


## Matching

<a id="tc-learn-05"></a>

### TC-LEARN-05: An Unmatched document finds its PO by itself when the PO or the vendor arrives

**Priority:** High · **How:** Automated · **Refs:** DEC-115

**Steps**

1. Covered by the tests named (made-up mail; a stub gives the model's answer).

**Expected:** It moves to Waiting for review, with an audit row. One a person has already filed or rejected is never brought back.

**Automated tests:** `test_again.py::test_an_unmatched_document_finds_its_po_when_the_po_arrives`, `test_again.py::test_a_document_a_person_filed_is_not_brought_back`

**Latest:** Owner: not recorded.


<a id="tc-learn-06"></a>

### TC-LEARN-06: A vendor's own part number is suggested after a correction and used only after a Yes

**Priority:** Critical · **How:** Automated · **Refs:** DEC-115

**Steps**

1. Covered by the tests named (made-up mail; a stub gives the model's answer).

**Expected:** Typing the PO line for a part number the app could not place suggests it once. Nothing changes until a person says Yes; then that vendor's waiting and later documents match by it, with a note. No is remembered. It can be forgotten on the vendor's page. It never applies to another vendor or to our own POs, and our own number always comes first.

**Automated tests:** `test_vendor_parts.py::test_a_correction_is_suggested_once_and_used_only_after_a_yes`, `test_vendor_parts.py::test_no_is_remembered_and_the_question_is_not_asked_again`, `test_vendor_parts.py::test_forgetting_a_part_number_puts_the_question_back`, `test_vendor_parts.py::test_a_part_number_belongs_to_its_vendor_only`, `test_vendor_parts.py::test_what_is_never_suggested`, `test_vendor_parts.py::test_our_own_number_comes_first_and_a_disagreement_goes_to_a_person`, `test_vendor_parts.py::test_the_page_to_return_to_is_never_an_address`

**Latest:** Owner: not recorded.


## Health

<a id="tc-learn-07"></a>

### TC-LEARN-07: The silent record counts what the app would have accepted against what a person did

**Priority:** High · **How:** Automated · **Refs:** DEC-115

**Steps**

1. Covered by the tests named (made-up mail; a stub gives the model's answer).

**Expected:** Each document read is counted once, by kind: accepted as read, corrected or its entry removed later, refused, accepted in one press (counted apart, because nobody opened it), still waiting, or needing a check. Nothing is accepted without a person.

**Automated tests:** `test_silent_record.py::test_each_document_is_counted_once_by_what_a_person_did`

**Latest:** Owner: not recorded.


## Review screens

<a id="tc-learn-08"></a>

### TC-LEARN-08: In Chrome: a forwarded PO brings its vendor, clean documents are accepted in one press, and a part number is remembered

**Priority:** Critical · **How:** Browser · **Refs:** DEC-115

**Steps**

1. A colleague's forward of our made-up PO LV-7001, to a vendor the app does not have, waits on Review.
2. Press Accept clean documents.
3. Open the vendor under Vendors.
4. Two invoices arrive that print the vendor's own part number GLX-77-B. Open the first, type line number 1 and accept it.
5. Press Yes, remember.
6. Wait a few seconds and open Review again (the script makes the app's look itself, because it runs the app without its clocks).
7. Open the vendor again, then Health.

**Expected:** The vendor is saved with its email and postal address, and PO LV-7001 is created with the date inside the forward. After the first invoice the page asks whether to remember that GLX-77-B is our BLT-M8x40. After Yes, the second invoice has nothing to check and is offered by the button. The vendor's page lists the part number with a Forget button. Health shows the table of what the app would have accepted by itself.

**Automated tests:** `test_vendor_parts.py::test_a_correction_is_suggested_once_and_used_only_after_a_yes`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-LEARN-08 in Chrome](screenshots/TC-LEARN-08.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-LEARN-08 in Chrome](screenshots/TC-LEARN-08-2.png)

</details>

<details><summary>Screenshot 3</summary>

![TC-LEARN-08 in Chrome](screenshots/TC-LEARN-08-3.png)

</details>

<details><summary>Screenshot 4</summary>

![TC-LEARN-08 in Chrome](screenshots/TC-LEARN-08-4.png)

</details>

<details><summary>Screenshot 5</summary>

![TC-LEARN-08 in Chrome](screenshots/TC-LEARN-08-5.png)

</details>

<details><summary>Screenshot 6</summary>

![TC-LEARN-08 in Chrome](screenshots/TC-LEARN-08-6.png)

</details>


## Accepting documents

<a id="tc-acc-15"></a>

### TC-ACC-15: An accepted document shows the PO line whose number a person typed

**Priority:** Medium · **How:** Automated · **Refs:** DEF-072

**Steps**

1. Covered by the test named: the vendor's own item code, no line number, and line 1 typed by the person.

**Expected:** After Accept the document's page shows Line 1 with our item, and no longer says No PO line matched.

**Automated tests:** `test_accept.py::test_an_accepted_document_shows_the_po_line_whose_number_a_person_typed`

**Latest:** Owner: not recorded.


## Hostile mail

<a id="tc-mail-30"></a>

### TC-MAIL-30: Long text made to be slow to read is read in seconds

**Priority:** High · **How:** Automated · **Refs:** DEF-082, DEC-09

**Steps**

1. Covered by the test named: ten functions that read a whole message, each given 100,000 characters of about 120 repeated shapes.

**Expected:** Every one finishes within 5 seconds. Before the fix they took longer than that, some for minutes.

**Automated tests:** `test_slow_text.py::test_long_hostile_text_is_read_in_seconds`

**Latest:** Owner: not recorded.


## Mailboxes

<a id="tc-mail-31"></a>

### TC-MAIL-31: With a Microsoft 365 mailbox the app never offers or names Gmail

**Priority:** Medium · **How:** Browser · **Refs:** DEF-076, FB-5

**Steps**

1. With a Microsoft 365 mailbox connected, open Mailboxes as an admin.
2. Open Settings.

**Expected:** Mailboxes says the Microsoft 365 mailbox is connected when the app is set up and is read-only, with no Connect button. Settings has no Read only unread mail.

**Automated tests:** `test_mailboxes.py::test_a_microsoft_365_app_never_offers_gmail`

**Latest:** Claude, Chrome: Pass 12/31/2026. Owner: not recorded.

<details><summary>Screenshot</summary>

![TC-MAIL-31 in Chrome](screenshots/TC-MAIL-31.png)

</details>

<details><summary>Screenshot 2</summary>

![TC-MAIL-31 in Chrome](screenshots/TC-MAIL-31-2.png)

</details>
