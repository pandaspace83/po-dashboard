# PO Dashboard: Operations runbook

2026-11-04 · **Draft. Only the install and start commands in §2 exist and have been run so far.** Commands marked
*(PD-n.n)* are filled in and tested when that task is done (PLAN.md). Until then this page says what the runbook must
cover.

## 1. Where things live

| What | Where |
|---|---|
| Code | the cloned repository on the office Mac, anywhere under `~/Projects` (never Desktop, Documents or iCloud) |
| Database, stored originals, logs | the data folder, default `~/Library/Application Support/PO Dashboard/`; the log is `logs/app.log` (600, 1 MB, five kept): routes, status and timings with a request id, never a message, a query or a password. A user can quote the id shown in the `X-Request-ID` header |
| Backups | a folder the user chooses, outside iCloud; 35 days kept |
| Mailbox tokens or secrets | the office Mac's Keychain, one entry per mailbox, "PO Dashboard mailbox ..." |
| The key that seals TOTP secrets | the macOS Keychain, entry "PO Dashboard sealing key" (PD-1.9b) |
| Settings | the Settings screen (stored in the database); `.env` only for development, git-ignored |

## 2. Install and first run (PD-0.3, PD-7.1)

**Works today:**

1. Clone the repository under `~/Projects`. You need `uv` and Ollama (`brew install uv ollama`), and Tesseract for
   scanned PDFs (`brew install tesseract`).
2. `scripts/setup.sh`. It installs the dependencies and the pre-commit guard, states the model size (9 GB) and asks
   before downloading.
3. `uv run po-dashboard serve`, then open http://127.0.0.1:8000.

To check a change: `uv run ruff check . && uv run mypy && uv run pytest`.

**First sign-in:** `uv run po-dashboard user create-admin` (§10). The made-up sample documents are built by `evals/golden/generate.py`
(there is no demo script). On the owner's Mac the app runs as a service (§3) and laptops are let in as in §11; on the client's PC it is the
container install in §17 and §18.

## 3. Run as a service (PD-6.4)

A launchd user agent starts the app at login and restarts it if it stops. Commands for install, status, stop and
uninstall are `scripts/service.sh install|status|stop|uninstall`. Logs: the data folder's `logs/`. Logs hold ids and
counts, never document text.

**Keep the office Mac awake and logged in.** Set it not to sleep (System Settings → Energy) and leave its account logged
in; locking the screen is fine. If it sleeps or restarts, the first scan afterwards reads everything since the last
success, so no mail is missed. **After a power cut or restart, someone must log in at that Mac** (PD-6.4). Until then
laptops get a connection error, and nothing in the app can warn them, because the app is not running.

## 4. What to check each day

The dashboard health strip: **last scan** (should be within 10 minutes while the Mac is awake), **model reachable**,
**documents waiting for review**, **last backup**. A red banner or a `scan_stale` alert means a scan has not succeeded
for 30 minutes.

## 5. When something goes wrong

| Symptom | Likely cause | Do this |
|---|---|---|
| A mailbox shows "needs reconnect" | its access lapsed or was revoked, for example after a password change | Mailboxes → Reconnect Gmail (on the office Mac, §16), by someone with access to that mailbox. Permission changes can take up to 2 hours to apply |
| A laptop cannot reach the app | the office Mac is off, asleep or logged out; or that laptop is off the office network | Check the office Mac first. From outside the office, use the company's VPN |
| A browser warns about the certificate | this laptop has not trusted it yet, or it has expired | §11. Do not click through the warning: that is how a fake page would look |
| Banner: "can't read mailbox" after a change | the app's permission was changed on the mail system's side | Ask the company's admin to check that the app's access covers that mailbox |
| Banner: "model not reachable" | Ollama not running, or the model missing | Start Ollama; `ollama list` shows `qwen2.5:14b-instruct`; pull it if missing |
| Documents stuck "processing" | the app stopped mid-document | Restart the service; the document is retried; nothing is lost because the position moves only after storage |
| Home says "Waiting to be read" and the number does not go down | the model is not reachable (Home says so beside it), or the model is slow: the first read after Ollama loads a 14b model can take minutes | Start Ollama and check `ollama list`. Nothing is lost and nothing is marked failed while the model is down; the documents are read when it is back |
| Home shows "Failed documents" above 0 | the model gave no usable answer for those documents, after 4 tries or at once | Open Failed documents (the tile). Retry puts a document back in the queue; Dismiss files it with a reason. If many fail together, check the model first |
| Every document is flagged or Unmatched | wrong vendor domains, or POs not entered | Check the vendor's domains; enter the missing POs |
| Slow extraction | machine short of memory | Close other apps; or choose a smaller model in Settings (lower accuracy) |
| Wrong data was accepted | a person accepted a misread document | Edit the facts on the PO (recorded in the audit trail); report the document so it joins the golden set |
| The Mac was off for days | | Start it; the catch-up scan reads everything since the last success |
| A document says "not read" or "failed" with a reason | it is over a limit, damaged, or hostile; it is kept as it came (DEC-51, DEC-53) | Open the original from the message. If a real vendor's file is refused, report it (name the file, not its contents) so the limit can be looked at |
| The banner says "N documents waiting: the safe reader is not available" (the log: "No sandbox for the document reader") | the reader's fence is missing or failed its self-check: a macOS update removed or changed `sandbox-exec` (RISK-14), or on Linux the reader container is down (DEC-101). A failed self-check is tried again every five minutes | Nothing is read and nothing is lost: documents wait and are read once the fence is back. Tell the developer; do not switch the check off |

## 6. Backup and restore (PD-6.5)

**Built 2026-11-11 (the nightly schedule and the 35-day pruning came with GL-4, below):**

- **Back up now:** `uv run po-dashboard backup --to ~/Backups` (a folder on this Mac, outside iCloud, Desktop and
  Documents; the command refuses those, and refuses a folder inside the data folder). It makes a new folder with the
  database (a consistent copy made with SQLite's own backup call: it is safe while the app runs, and a plain file copy of
  a database in use is not), every stored original, and a manifest of hashes. It checks its own copy before it says done.
  It never overwrites a backup and never deletes one.
- **Restore:** stop the app, then `uv run po-dashboard restore ~/Backups/<folder> --into ~/NewDataFolder`. It verifies the
  backup first (hashes and integrity), and goes only into a folder that has no database, so it cannot damage the data you
  have. Start the app against it with `PO_DASHBOARD_DATA=~/NewDataFolder`. Move the old data folder aside yourself once
  you have checked the result; nothing deletes it for you.
- **Before every upgrade** the app makes a safety copy in the data folder's `backups/` folder when a migration is about to
  change a database that has data, and does not start if that copy fails. It also refuses, in plain words, a database that
  a newer version of the app has changed.
- **On the owner's Mac, by hand:** run the backup command before every update and once a week. The Mac has no nightly
  run; stored originals exist in only one place until you do.
- **Nightly, on the pilot and the server (built 2026-12-03, GL-4, TC-OPS-15):** when `PO_DASHBOARD_BACKUP_REPO` is set
  (a folder, in the container `/mnt/backup/po`), the app makes the same backup into a staging folder inside its data
  folder at `PO_DASHBOARD_BACKUP_TIME` (default 02:30, the machine's time zone), copies it into a restic repository
  (encrypted and compressed; each file is stored once, so a night costs only what changed), keeps 35 daily copies,
  checks the repository and removes the staging folder. The password is the secret file `backup-password` in the
  secrets folder (owner-only, never in a setting); **print a copy and keep it with the client: without it no backup
  can be read.** A run that fails is tried again an hour later, and a restart or a PC that was off runs one within
  minutes. The banner says when backups are not set up, or when none has worked for 36 hours.
- **Removal:** `restic forget --group-by host --keep-daily 35 --prune` on the app's own repository is the only thing the
  app removes; the owner approved it with the design (ARCHITECTURE §18.7, 2026-12-02). Nothing else is pruned and no
  other file is deleted, except the staging folder this job made. (Before 2026-12-22 it trimmed nothing, DEF-068.)
- **On the cloud server (built 2026-12-22, PT-B.3.2, TC-OPS-27):** the repository is `azure:restic:/`, the container in
  the backup subscription (`compose.production.yaml` sets it), and the env file sets `PO_DASHBOARD_BACKUP_ACCOUNT` to
  `backup.bicep`'s output `storageAccountName`. restic signs in as the server's own identity; there is no key to keep.
  The storage lets in the server's subnet only, keeps 35 days of versions, and mails the owner and the client's
  administrator when nothing is written for 36 hours and when its protection or alerts are changed (PT-B.3.3, TC-OPS-28;
  what each alert means and what to do is written in PT-B.3.4).
  Its cache is `restic-cache` in the data folder, and each night also reads back a thirtieth of the stored data. A
  night that cannot reach the storage fails and is tried an hour later, like any other.
- **Restore from a nightly copy:** stop the app, then
  `po-dashboard restore --from-restic /mnt/backup/po --password-file <file> --into <empty data folder>` (add
  `--snapshot <id>` for an older night). It restores into a new, empty folder, verifies the backup inside as above, and
  touches nothing that exists. On the cloud server the repository is `--from-restic azure:restic:/`, run in the app
  container; a rebuilt server first needs `backup.bicep` deployed again with its new identity (ARCHITECTURE §19.5).
- **Still to come:** a second copy on a different disk (the external drive, if the client wants it), and one restore
  drill on the client's PC before go-live (the GL-5 checklist), then monthly.

## 7. Update (PD-6.5)

`git pull`, then restart the service. **Run exactly one copy of the app**: the scanner, the SQLite file and the held upload previews all assume a single process, and a second copy would break them. On start the app backs up the database (§6), then applies migrations. If a migration
fails the app does not start and says why; restore the backup and report it. After an update, reload each open tab once
with Cmd-Shift-R (Safari: Cmd-Option-R) so the browser picks up the new stylesheet and script.

## 8. Moving to another machine

Install there (§2), then copy the data folder only if the old machine is retired: stop both services first, so two
copies never scan the same mailbox with different saved positions.

## 9. Leaving the mailbox

To stop the app reading a mailbox: Mailboxes → Disconnect, which deletes its token from the Keychain. To stop it
completely, stop the service as well and ask the company's admin to remove the app's access. Local data stays until the
owner deletes the data folder.

## 10. Sign-in and lost access (PD-1.9)

Designed in ARCHITECTURE §10.1. **Working now:** `create-admin`, `create`, `reset-password`, `unlock`, `list`. The rest (the second factor, the Users screen) is not built. Run these at the office Mac, as the account that runs the app. Each is recorded
in the audit trail.

| Problem | Do this |
|---|---|
| New install, no admin yet | `uv run po-dashboard user create-admin` |
| Forgot a password | `uv run po-dashboard user reset-password <email>` prints a temporary password (the Users screen comes in PD-1.9c) |
| Add a person | `uv run po-dashboard user create <email> --role buyer` prints a temporary password, shown once |
| *(when the second factor returns)* Lost the phone | Sign in with a recovery code, then re-enrol. With no codes left: an admin resets it, or `uv run po-dashboard user reset-2fa` |
| "Too many wrong attempts" | Wait 15 minutes, or `uv run po-dashboard user unlock` |
| *(when the second factor returns)* "Sign-in is unavailable: cannot read the key" | Unlock the login Keychain at the Mac and answer any Keychain prompt. The scanner keeps running meanwhile |
| *(when the second factor returns)* Database restored on another Mac | Passwords still work. Run `reset-2fa` for each person, because the sealing key stayed in the old Mac's Keychain |

## 11. Letting a laptop in (PD-6.3a)

Designed in ARCHITECTURE §11; not built yet. Each laptop does this once. Nothing is installed apart from trusting the
certificate, and the sign-in itself does not change.

1. Get the office Mac's certificate file, and trust it in that laptop's system (the steps differ for Mac and Windows, OPEN-14).
2. Open the app's address, `https://<office Mac's name>.local:<port>`, and bookmark it.
3. Sign in. An admin hands you a temporary password the first time.

The steps and the real address go here once they have been tested on the real office network.

## 12. Importing purchase orders from a spreadsheet (PD-1.2)

**Purchase orders**, then **Import CSV or Excel**, then **Download a template** shows the columns. An Excel workbook
(.xlsx) works as well as CSV: the first sheet is read, and only the values saved in it (DEC-47). One row per PO line; rows sharing a
PO number make one PO. Required: `po_number, vendor, currency, line_no, item, quantity, unit, unit_price`. Optional:
`date_sent, buyer, description, requested_date`. Dates are `12/31/2026` or `2026-12-31`; numbers use digits and a dot (no thousands
separator); the file can be **UTF-8 or Windows-1252** (what QuickBooks and older Excel write); columns are found by name in any order, and columns the import does not use are skipped and counted. The vendor must already be on the **Vendors** page, spelled the same
way. The file goes in whole or not at all, and a PO number that exists is never overwritten. If the page lists problems,
fix those rows and import again: nothing from the failed attempt was kept.

## 13. Importing vendors (PD-1.11, DEC-44)

**Vendors → Import vendors** takes a CSV with the columns `vendor_name` and `contact_email` (both required), `contact_name`, `email_domains`, `notes`; **Download a template** gives an example. Upload it as often as you like: a new vendor is created, an existing one gets any new email domain added, and nothing already entered is overwritten. A row with no email, or with an email already used by another vendor, is skipped. A row with a problem is listed and skipped; the rest go in. A domain that already belongs to another vendor is never moved.

## 14. Using the screens (DEC-45)

- **Home** lists what needs doing, most urgent first, each with its next step; "All clear" means nothing needs you. Home
  and Open items update themselves every minute; that does not keep you signed in, so after 30 idle minutes the tab goes
  to the sign-in page.
- **Lists:** click a column heading to sort (again to reverse); 50 rows a page. Filters apply as you choose them. The
  address keeps the view, so a bookmark or Back returns to it.
- **Keys:** `/` puts the cursor in the page's search box. In a vendor box, type, then the arrow keys and Enter; Esc
  closes the list. Esc also closes the account menu (your email, top right: Change password, Sign out).
- **Dates** are shown as QuickBooks shows them, 11/06/2026, and times in the office's time zone.

## 15. Going live: loading the open POs from QuickBooks (PD-1.10a, DEC-46)

Once, at go-live; after that, POs come from the emails.

1. **Vendors first.** Import the vendor file (§13) so every vendor on the open POs is in the app, with its email.
2. **Export the report.** In QuickBooks run **Open Purchase Orders** (the detail report), all vendors and all dates, and
   export it as CSV or Excel. Keep QuickBooks' name, such as `Open POs 110526 Project.CSV`: the six digits are the export
   date (MMDDYY). Do not convert it. **Reports → Purchases → Open Purchase Orders Detail** (Dates: All, exported to
   Excel without edits) works too: it has no Item column, so each line's item is read from the part-number heading
   above it, and lines under Other Charges → Shipping are skipped as charges (tried on the client's export,
   2026-12-03: 44 POs, 149 lines, no problem rows). Its name has no date, so type the export date on the preview.
3. **Preview.** **Purchase orders → Load from QuickBooks**, choose the file, **Show what it would do**. Nothing changes
   yet. The page lists the POs to create, any **waiting for a vendor** (add those vendors, then load the same file again),
   any already in the app (left alone), partly received lines and any price it had to round.
4. **Create.** Check the export date and press **Create N purchase orders**. All are created, or none.

The report uploaded on **Import CSV or Excel** by mistake is recognised and shows this same preview; nothing is created
until Create is pressed. The app's own import file uploaded on **Load from QuickBooks** is refused with a link to
**Import CSV or Excel**.

What it does: currency USD, unit EA; the QuickBooks date is kept as the **PO date (QuickBooks)** and the date sent is left
empty, so the app does not flag a missing acknowledgement it never had the chance to see; a customer named on a line is
shown as "· for <customer>"; a line partly received gets "received N per QuickBooks export of <date>". What it never
does: create vendors, change a PO already in the app, read `Other 1`, `Print` or the delivery dates (those come from
emails), or close anything. Closing from the weekly export waits for OPEN-20.


## 15a. Customer orders (PD-8.2)

**Customer orders** in the top bar is for the purchase orders that customers send to RaceSpec; it is separate from
Purchase orders (what RaceSpec sends to vendors). Everyone signed in can use it.

1. **Add the customer first** (Customers). Write the names QuickBooks uses for it, spelt the same, and the email domains
   its orders come from. A customer is found only by an exact name or domain, never by a similar one.
2. **File an order** with New customer order, or Import CSV or Excel (download the template). A file is previewed first:
   it shows what each order would do and files nothing until you confirm.
3. **Same order again:** the same number with the same terms changes nothing. The same number with different terms
   becomes a revision that waits: open the order, read the changes listed, then Approve or Reject (a reason is needed).
4. **Waiting for a customer:** an order whose customer was not found waits on that page. Choose the customer, or write the
   name of a new one, and it is filed as it came. Reject one that is not yours, with a reason.

Nothing here reads email yet: customer orders come in by hand or by file until the email reader is built (PD-8.8).

**Sales invoices (PD-8.3).** From Customer orders, Sales invoices, upload a QuickBooks Desktop sales export (CSV or Excel).
Until a real export has been seen the app is tested on made-up files only (OPEN-22), so check the preview each time.

1. **Upload, then read the preview.** It says which row holds the column names, whether matching will be by line or by
   invoice total, how many invoices are new, already known, changed or sharing a number, and which rows were not read and
   why. Nothing is kept yet.
2. **Check the columns** under "Which column holds what"; change any that are wrong and press Show again.
3. **Say what dates the export covers** (suggested from the invoice dates). The app never calls an order unbilled without them.
4. **Keep this upload.** The file, every row and the dates are stored. An invoice already accepted is never overwritten: one
   that changed shows "needs review" with what the later upload said. The same file again is refused.
5. **Customers the export names that the app does not know** are kept without a customer; choose each one under
   "choose the customer". The name is then remembered for the next export.

## 16. Connecting the Gmail test mailbox (PD-3.5, DEC-50)

Use a **dedicated test Gmail account** that holds only made-up mail (DEC-13). The app reads it with the `gmail.readonly`
permission only, so Google itself refuses a send, move or delete. Nothing secret goes in a file or in chat.

> **Since 2026-11-23 the test inbox also holds real vendor mail (DEC-78).** The app on this Mac is still connected to
> it, so `po-dashboard serve` would read that mail on its first scan. Do not start the app with the Gmail mailbox
> connected until PD-4.7 has passed and the owner has confirmed each real email (PLAN PD-4.7 step 4).

**Once, in the Google Cloud console (free):**
1. Create a project (any name). Under *APIs and services* turn on the **Gmail API**.
2. *OAuth consent screen*: user type **External**, publishing status **Testing**. Under *Test users* add the test Gmail
   address. Under *Data access* add the one scope `.../auth/gmail.readonly`.
3. *Credentials*, *Create credentials*, *OAuth client ID*, application type **Desktop app**. Keep the client id (it ends
   `.apps.googleusercontent.com`) and the client secret to hand; do not paste them anywhere but the prompt below.

**Then, in Terminal on this Mac:**
1. `uv run po-dashboard mailbox gmail-client` asks for the client id and secret at hidden prompts and saves them in the
   Keychain.
2. `uv run po-dashboard mailbox connect-gmail` opens Google's sign-in page. Sign in as the test account and allow
   read-only access. Add `--days 7` to also read the last seven days of mail (the default 0 reads only mail that arrives
   after connecting, so an old inbox does not flood the Unmatched queue).
3. The scanner (running inside `serve`) picks the mailbox up on its next 5-minute tick.

**Or on the Mailboxes screen (PD-3.7, admins only).** With the client saved (step 1 above), open
`http://127.0.0.1:8000/mailboxes` **in a browser on this Mac**, press *Connect Gmail* (or *Reconnect Gmail* if it says
needs reconnect), then *Continue to Google* and sign in. Google sends the browser back to the Mac you are on, so this
cannot be done from a laptop (the page says so), and while HTTPS is on it is done in Terminal instead. The page shows
each mailbox's state, its last check and why a scan failed, and a *Disconnect* button. Version 1 connects one mailbox: to
use a different account, disconnect the first.

**Weekly, while the Google project is in Testing mode:** Google ends the sign-in after about 7 days. The scan then stops
for that mailbox, Home's last-scan tile ages, and the mailbox is marked *needs reconnect*. Run `connect-gmail` again; no
mail is lost, because the saved position is kept. `uv run po-dashboard mailbox disconnect-gmail ADDRESS` forgets the saved
sign-in (the mail already stored stays).

## 17. Pre-deployment checklist: the pilot on the client's PC (GL-5, owner 2026-12-02)

**Nothing is installed on the client's PC until every item in parts A to E is ticked, and the owner has walked through
the list with Claude, item by item.** Must-haves only; the extras in part F are advice, not gates. Production (GL-7)
gets its own list on top of this one. Tick a line only when the "How we know" column has been done, not when it is
believed. Write the date and who checked beside each tick; this list is the record.

**Rehearsed 2026-12-04 on the owner's Mac in Docker:** parts D and E pass there (`scripts/pilot_dry_run.sh`, TC-OPS-19) and the install script's checks pass (`scripts/install_check.sh`, TC-OPS-18). They are still to be ticked on the client's PC, because WSL, Tailscale and the real OneDrive folder are involved.

Status: `[ ]` open, `[x]` done and checked. **Written 2026-12-04. A1 to A5 ticked the same day, and A6 on 2026-12-05, on the owner's word that the client's approvals are in hand; the written copies belong in `real-docs/` (laptop-only), and A4's spending limit is still seen on the client's screen at the PC.**

### A. The client says yes, in writing (OPEN-47 (a) to (e))

| # | Check | How we know | Who | Status |
|---|---|---|---|---|
| A1 | The client approves the pilot on their PC. | A written message (email is enough) naming the PC and the pilot. | Client | [x] 2026-12-04, owner |
| A2 | The client approves Claude (Anthropic) as the AI provider, knowing documents are sent to it (DEC-98 (2)). | Written, and the approved-provider list in the app's settings names only that provider. Until then only made-up documents go to any provider. | Client | [x] 2026-12-04, owner |
| A3 | The client's IT allows WSL2, Docker Engine and Tailscale on the PC (OPEN-35 (a), OPEN-47 (b)). | Written answer. | Client | [x] 2026-12-04, owner |
| A4 | The Anthropic account is opened and paid by the client, with a monthly spending limit set in the console (DEC-100). | The client's administrator shows the limit screen; the key is created by them and typed in by them. | Client | [x] 2026-12-04, owner |
| A5 | The forwarding rule exists (OPEN-44) and the client has named their buyers. | One test forward arrives in the purchasing mailbox. The app's approved-buyers list (DEC-101 (3)) is built with Phase 10 (PD-10.4), after the pilot starts: until then a person accepts every document. | Client + owner | [x] 2026-12-04, owner |
| A6 | **Only if support from home is wanted:** the client approves it in writing: who (the owner), for how long (an end date), and that it is read-and-restart only (§18). | A written message; the end date is in the client's calendar and the tailnet's access policy. | Client | [x] 2026-12-05, owner (agreed by phone; the end date is set at the visit) |
| A7 | The client knows, before the visit, that the tailnet needs Tailscale's paid business plan, priced per person each month: Tailscale's free plan is for non-commercial use only (OPEN-54, owner 2026-12-15). Seats: the people who use the app, plus the owner for support. | The client's administrator picks the plan on the tailnet's billing page, in the client's name (DEC-100). | Client + owner | [ ] |

### B. Microsoft 365: one mailbox only (DEC-101 (4), ARCHITECTURE 18.5)

| # | Check | How we know | Who | Status |
|---|---|---|---|---|
| B1 | The app is registered by the client's administrator with a certificate and **no permission in Entra at all** (the default `User.Read` removed); its only access is the Exchange role `Application Mail.Read`, scoped in B2. | The registration's API permissions list is empty; the certificate is listed with the expected thumbprint. | Client's admin | [ ] |
| B2 | An Exchange access policy limits that registration to the purchasing mailbox. | `po-dashboard mailbox check --mailbox <purchasing> --other <another mailbox>` exits 0: the own mailbox reads and the other is refused. **Run on the PC; keep the output.** | Owner + admin | [ ] |
| B3 | The certificate's private key is in the secrets folder only, and the client holds a copy of the key and its renewal date. | `ls -l /run/secrets` shows mode 0400 owned by the app; the renewal date is in the client's calendar. | Client's admin | [ ] |

**The visit, in order:** the printable sheet (made 2026-12-05) follows this list in the order things are done. Two orders matter: systemd and Docker Engine go in **before** `install.sh` (it checks Docker first), and the tailnet's DNS name is read from Tailscale's admin console **before** `install.sh` (its `--host` is `po-dashboard.<tailnet name>`). The client's CFO sits in and signs in; Microsoft 365 steps need a Global Administrator (or Application plus Exchange Administrator).

### C. The PC and WSL (ARCHITECTURE 18.1, 18.8). About an hour at the PC; the pilot's biggest unknown

| # | Check | How we know | Who | Status |
|---|---|---|---|---|
| C1 | The PC is Windows 11, on all the time, with 32 GB or the memory the app needs, disk encrypted (BitLocker or the Windows equivalent) and Windows Update on. | System info; the encryption screen. | Owner | [ ] |
| C6 | **Before C2:** WSL belongs to a Windows account kept for the app only: a local account with a strong password, not an administrator, that nobody uses for email, browsing or daily work. That account can become root inside Linux (`wsl -u root`, no password), so whoever controls it, or can reset its password (any administrator of the PC), reaches the secrets and all the data; keep the PC's administrators to the few who need it. An administrator turns on the WSL feature; then, signed in as this account, install Ubuntu and run C2 to C4 there; `register-keep-wsl-task.ps1 -Account <PC>\<account>` makes the task run as it. | `check-after-restart.ps1` says the task's account is not an administrator; signed in as anyone else, `wsl -l` lists no Ubuntu. | Owner + client's admin | [ ] |
| C2 | WSL2 with Ubuntu and systemd on; `/etc/wsl.conf` has `automount` off (Linux cannot see C: and QuickBooks), `interop` off and `mountFsTab` on. | In WSL: `ls /mnt/c` is empty or missing; `ls /proc/sys/fs/binfmt_misc` has no WSLInterop entry. | Owner | [ ] |
| C3 | Docker Engine (not Docker Desktop) runs in WSL; the app and reader containers start from the pinned image. | `docker ps` shows both healthy; the image digest is the one written in the install notes. | Owner | [ ] |
| C4 | The app is reached only over Tailscale, signed in with the client's Microsoft accounts. **Never Funnel**, no router port forwarded. Set up with `deploy/tailscale-setup.sh`; the administrator's part is in `docs/TAILSCALE.md`. | From a laptop on the tailnet the page opens; from a phone off the tailnet it does not; `tailscale funnel status` shows off; the app listens on 127.0.0.1 only, and Windows itself cannot open it: `localhostForwarding=false` in the WSL account's `.wslconfig` (set by `register-keep-wsl-task.ps1`; `check-after-restart.ps1` checks it). Someone who wants the app on the PC itself installs Tailscale on Windows too. | Owner | [ ] |
| C5 | After a Windows restart, with nobody signed in, everything comes back by itself, including after an update restart. The scheduled task is made once by `deploy/windows/register-keep-wsl-task.ps1`; `deploy/windows/check-after-restart.ps1` is the check. | Restart the PC, wait 10 minutes, open the page from a laptop. Do it twice. | Owner | [ ] |

### D. The app's own fences

| # | Check | How we know | Who | Status |
|---|---|---|---|---|
| D1 | The profile is `pilot` and the app refuses a wrong setting. | The app starts; a deliberately wrong setting (for instance a missing allowed host) is refused by name (see TC-OPS-07). | Owner | [ ] |
| D2 | The reader refuses to run without its sandbox. | Stop the reader container: a document waits and an alert shows; nothing is read in the app's own process (TC-OPS-08, TC-OPS-14). | Owner | [ ] |
| D3 | No secret is in a file in the repo, an environment variable, a log or the image. | `docker inspect` shows none; the release script's check passes; `scripts/check_no_real_docs.py` passes. | Owner | [ ] |
| D4 | The first admin and every person's account exist; nobody uses a shared password (§10). | `po-dashboard user list`. | Owner | [ ] |
| D5 | The model call goes only to the approved provider, with the daily token ceiling set. | One test document (made-up) reads; the call record shows the provider, model, tokens; a call to a provider not on the list is refused (TC-OPS-12). | Owner | [ ] |
| D6 | Mail is never sent, moved or deleted by the app. | The test that enforces it passes in the release's CI (DEC-07). | Owner | [ ] |

### E. Backups and getting back (ARCHITECTURE 18.7, §6 above)

| # | Check | How we know | Who | Status |
|---|---|---|---|---|
| E1 | The nightly encrypted backup runs and the banner stays quiet. | At the visit: `docker compose exec app po-dashboard backup-now` says "Backed up" and the banner has no backup warning; the next morning `restic --no-cache snapshots` shows the night's copy too; the app shows no "no backup for 36 hours" banner. | Owner | [ ] |
| E2 | **One restore test**, on a different folder, from the backup and the key the client holds. | `po-dashboard restore --from-restic ... --into <empty folder>` finishes; the restored database opens and lists the same POs. Write down how long it took. | Owner + client | [ ] |
| E3 | The backup password is held by the client (not only on the PC). | The client's administrator confirms where it is kept. | Client | [ ] |

### F. Cheap extras (advice; the owner decides each)

Windows Firewall and Defender on; a spending alert at the AI provider; the PC does not sleep; the app's logs are checked
in the first week; the client knows who to call and what "documents are waiting" means; a plan for switching the app off
(stop both containers, revoke the Microsoft 365 registration, revoke the AI key).

### G. Still to build before the walk-through (GL-5 work, not yet written)

These are found by writing the list; each needs a task and, when built, a test case:

1. **`po-dashboard backup-now`** (check E1 at the visit): built 2026-12-05 (TC-OPS-21), and used by the Mac dry run.
2. **The install script**: written (`deploy/install.sh`, with `po-dashboard mailbox connect-graph` for the mailbox) and
   tested in Ubuntu (TC-OPS-18). Still to try on the PC itself: the WSL restart, the drive mount and Docker.
3. **The Windows scheduled task** that starts WSL at boot with nobody signed in (C5): written
   (`deploy/windows/register-keep-wsl-task.ps1`, `keep-wsl-running.ps1`, `check-after-restart.ps1`). Not run at all:
   there is no PowerShell here (a test container for it would not run on this Mac), so its first run, syntax included, is
   the hour at the PC.
4. **The Tailscale set-up**: written (`deploy/tailscale-setup.sh`, and `docs/TAILSCALE.md` for the client's
   administrator, with a starting access policy); tried against no real tailnet yet. The administrator's Microsoft steps
   are in `docs/ADMIN_STEPS.md`.
5. **The first real tag** (`v0.1.0`), which is also the first run of the release workflow (TC-OPS-17); the install
   notes pin its digest.
6. **The soak test:** 24 hours with a restart, on the PC, with made-up documents first (was PD-6.6).
7. **The engineering review** (`docs/ENGINEERING_REVIEW.md`) refreshed and sent to the owner before go-live, as the
   owner's standing rule asks.
8. **The Opus security review** of the reader and the pilot's set-up (deferred from GL-4): **done 2026-12-11.** The
   reader, the secrets files, the gate, the AI gateway and the install and support scripts held. Fixed: WSL's Windows
   account (new C6), Windows' localhost forwarding off (C4), the release waits for all four checks, base images
   pinned by digest, a real interop check, and DEF-058 (a partly matching report closed an open line). The client's
   name and logo in the public repo were raised; the owner keeps them for now.

## 18. Watching the pilot from home (GL-5, ARCHITECTURE 18.12)

For the first weeks the owner can watch and support the pilot from home. It is **off until the client approves it in
writing (A6)**, it lasts to an end date, and it can do five things only.

**What the owner can do (as the user `po-support`, over the client's tailnet):** `status` (which containers run),
`bundle` (counts, times and fixed words about how the app is doing, no document text), `logs` (the last 300 lines of
the app's and the reader's logs, which hold ids, counts and the kind and place of an error, never its words or document text), `restart`, and `rollback` (back to the
image that ran before the last install). Nothing else: no shell as root, no Docker, no files, no data. Each is one fixed
line in `/etc/sudoers.d/po-dashboard-support`, run by `/opt/po-dashboard/support.sh`.

**What it cannot do:** read the database, the stored documents or the secrets; change the mailbox or any Microsoft
setting; send anything. (The user has a login on the Linux side and can look around as an ordinary user; the data and
secrets are readable only by the app's user and root.)

**Turning it on (the client's administrator, with the owner):**
1. `sudo ./install.sh ... --enable-support-access` (adds the user and its five rules).
2. `sudo /opt/po-dashboard/tailscale-setup.sh --support-ssh on`, and the tailnet's access policy gets the SSH rule in
   `docs/TAILSCALE.md`, allowing only the owner, as `po-support`, to the PC.

**Turning it off (on the end date, or any time earlier; the client's administrator needs no one's help):**
`sudo ./install.sh ... --disable-support-access`, `sudo /opt/po-dashboard/tailscale-setup.sh --support-ssh off`, and
the SSH rule is removed from the policy. Any one of the three ends it.

**The watch (the owner's Mac):** `scripts/pilot_watch.sh <the app's name on the tailnet>` checks `/health`, runs `status` and
`bundle`, and prints what needs a look: a mailbox not read for 30 minutes, the reader missing, no good backup for 36
hours, the disk nearly full, today's token ceiling nearly used, failures piling up. It exits 0 if nothing is red, 1 if
something is, 2 if the PC could not be reached. `PO_WATCH_NOTIFY=1` makes it tell the owner on the Mac. Run it by hand
each morning, or from launchd every few hours.

**Without shell access:** `po-dashboard support-bundle --to bundle.json` (inside the app container) makes the same
bundle; the client's person emails the file, and `po-dashboard support-judge < bundle.json` reads it.

**What to do with a red line:** a mailbox not read: check the Microsoft side (§17 B) and `logs`; the reader missing:
`restart`; no backup: `logs`, then ask the client's person whether the OneDrive folder is mounted (`status` of the PC);
a bad update: `rollback`. Write each real event in the test record as a defect only if it was the app's fault.

## 19. When a security scan fails

GitHub emails the owner when the Monday run of **Security scans** fails (ARCHITECTURE 18.9).
- **dependencies (OSV-Scanner), uv.lock:** a Python package has a known vulnerability. Read the advisory it names; update
  the package (`uv lock -P <name>`, then the full checks); if no fix exists yet or it cannot be reached, record why in
  `osv-scanner.toml` with an end date, never silently.
- **dependencies, the image:** an issue with a published fix. A Debian package: a new build picks up the fix, so push
  any commit (or run the workflow by hand) and release a new image. restic, Python or another binary: update its pinned
  version and checksum in the Dockerfile. If no fix can be taken yet, record why in `osv-scanner.toml` with an end date.
- **workflows (zizmor):** a workflow change is unsafe or does not parse; fix the workflow (DEF-053 is the example).
- Run the same locally: `scripts/osv_scan.sh --image` and `uvx zizmor==1.32.0 --offline .github/workflows`.
