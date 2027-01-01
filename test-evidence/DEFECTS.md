# Defects and retests

*Built from [test_record.toml](test_record.toml) by `scripts/test_record.py`. Do not edit by hand.*

Every failure is logged here the moment it is found, by whoever finds it: the case, the browser, what was seen and a screenshot; then the cause, the fix and its commit; then a retest with its own screenshot. Failures before 11/07/2026 are in [BUILD_HISTORY.md](../docs/BUILD_HISTORY.md) and are not repeated here.

| ID | Found | Case | Severity | Title | Status |
|---|---|---|---|---|---|
| [DEF-001](#def-001) | 11/07/2026 | [TC-QB-01](TEST_CASES.md#tc-qb-01) | Medium | The QuickBooks report uploaded on Import CSV or Excel was refused with a list of missing columns | Fixed, waiting for the owner's retest |
| [DEF-002](#def-002) | 11/07/2026 | [TC-SIGN-06](TEST_CASES.md#tc-sign-06) | Low | A buyer opening an admin address saw raw code instead of a page | Fixed, waiting for the owner's retest |
| [DEF-003](#def-003) | 11/11/2026 | [TC-MAIL-24](TEST_CASES.md#tc-mail-24) | High | One email with a long encoded Subject could exhaust the app's memory | Fixed, not committed yet |
| [DEF-004](#def-004) | 11/11/2026 | [TC-MAIL-24](TEST_CASES.md#tc-mail-24) | Medium | A message with 300,000 tiny attachments held the scanner for minutes and would write a file and a row for each | Fixed, not committed yet |
| [DEF-005](#def-005) | 11/11/2026 | [TC-MAIL-23](TEST_CASES.md#tc-mail-23) | Medium | A slow or broken document could hold the scanner without limit or stop the app | Fixed, not committed yet |
| [DEF-006](#def-006) | 11/11/2026 | [TC-MAIL-21](TEST_CASES.md#tc-mail-21) | Low | A file named .png that is really EPS reached Pillow's EPS reader | Fixed, not committed yet |
| [DEF-007](#def-007) | 11/11/2026 | [TC-MAIL-24](TEST_CASES.md#tc-mail-24) | Low | A silent connection to the Gmail sign-in listener could hold up the sign-in | Fixed, not committed yet |
| [DEF-008](#def-008) | 11/11/2026 | [TC-MAIL-10](TEST_CASES.md#tc-mail-10) | Low | A test lowered Pillow's pixel limit for the whole test run, so another test failed when the files ran in a different order | Fixed, not committed yet |
| [DEF-009](#def-009) | 11/11/2026 | [TC-SIGN-01](TEST_CASES.md#tc-sign-01) | Low | The browser check for the cursor in Email failed on a slow first page load, though the cursor was there | Fixed, not committed yet |
| [DEF-010](#def-010) | 11/12/2026 | [TC-MAIL-27](TEST_CASES.md#tc-mail-27) | Low | After connecting, the message gave a different start date from the table on the same page | Fixed and retested |
| [DEF-011](#def-011) | 11/12/2026 | [TC-MAIL-23](TEST_CASES.md#tc-mail-23) | High | With python.org's Python, every document failed: the sandbox refused Python's own restart | Fixed and retested |
| [DEF-012](#def-012) | 11/12/2026 | [TC-HOME-01](TEST_CASES.md#tc-home-01) | Low | The Home check counted the new Failed documents tile as a seventh purchasing count | Fixed and retested |
| [DEF-013](#def-013) | 11/12/2026 | [TC-QB-08](TEST_CASES.md#tc-qb-08) | Low | The check for the QuickBooks refusal read the page before the answer arrived | Fixed and retested |
| [DEF-014](#def-014) | 11/12/2026 | [TC-CO-08](TEST_CASES.md#tc-co-08) | Low | The top bar wrapped onto two rows when the Customer orders link was added | Fixed and retested |
| [DEF-015](#def-015) | 11/12/2026 | [TC-CO-08](TEST_CASES.md#tc-co-08) | Low | An order showed a different spelling of its number after a revision was approved | Fixed and retested |
| [DEF-016](#def-016) | 11/12/2026 | [TC-CO-09](TEST_CASES.md#tc-co-09) | Low | The names page said '1 invoice carry this name' | Fixed and retested |
| [DEF-017](#def-017) | 11/12/2026 | [TC-CO-16](TEST_CASES.md#tc-co-16) | Medium | The Customer orders CSV showed amounts as 25.000000 | Fixed and retested |
| [DEF-018](#def-018) | 11/12/2026 | [TC-CO-08](TEST_CASES.md#tc-co-08) | Medium | The admin's top bar wrapped onto two rows once the Review link was added | Fixed and retested |
| [DEF-019](#def-019) | 11/12/2026 | [TC-REV-01](TEST_CASES.md#tc-rev-01) | Low | The Review browser check clicked the wrong link and typed a PO number the app rightly refused | Fixed and retested |
| [DEF-020](#def-020) | 11/12/2026 | [TC-ACC-01](TEST_CASES.md#tc-acc-01) | Medium | After Accept, the Review page showed the model's values, not the ones the person accepted | Fixed and retested |
| [DEF-021](#def-021) | 11/12/2026 | [TC-QB-10](TEST_CASES.md#tc-qb-10) | Low | The charge-row browser check expected 6 new lines, but the earlier cases had already loaded those POs | Fixed and retested |
| [DEF-022](#def-022) | 11/12/2026 | [TC-INJ-04](TEST_CASES.md#tc-inj-04) | Medium | Disguised planted words were not caught | Fixed, not committed yet |
| [DEF-023](#def-023) | 11/12/2026 | [TC-INJ-02](TEST_CASES.md#tc-inj-02) | High | Planted words saying "this is no order" filed a document out of sight, with no flag | Fixed, not committed yet |
| [DEF-024](#def-024) | 11/12/2026 | [TC-INJ-03](TEST_CASES.md#tc-inj-03) | High | An email from outside the company that the model read as a PO was offered as a new PO | Fixed, not committed yet |
| [DEF-025](#def-025) | 11/12/2026 | [TC-GMAIL-01](TEST_CASES.md#tc-gmail-01) | Low | A reference code in a covering note's subject was read as a PO number, so the note sat in Unmatched | Open |
| [DEF-026](#def-026) | 11/13/2026 | [TC-ACC-05](TEST_CASES.md#tc-acc-05) | Medium | A PO accepted from an email gets no date sent, so it is never flagged 'no acknowledgement' | Fixed and retested |
| [DEF-027](#def-027) | 11/16/2026 | [TC-CO-08](TEST_CASES.md#tc-co-08) | Low | The top bar wraps onto two rows for an admin once a tenth link is added | Fixed and retested |
| [DEF-028](#def-028) | 11/16/2026 | [TC-AS-15](TEST_CASES.md#tc-as-15) | Low | The admin's top bar wraps onto two rows once Assistant is added | Fixed and retested |
| [DEF-029](#def-029) | 11/16/2026 | [TC-AS-16](TEST_CASES.md#tc-as-16) | High | A new sign-in could see the previous sign-in's assistant answers | Fixed and retested |
| [DEF-030](#def-030) | 11/16/2026 | [TC-AS-15](TEST_CASES.md#tc-as-15) | Low | Four flaws in the new TC-AS-15 script, not in the app: a check before the page settled, a wait the page's CSP refuses, a PO number the rules do not read, and the wrong box checked | Fixed and retested |
| [DEF-031](#def-031) | 11/16/2026 | [TC-AS-15](TEST_CASES.md#tc-as-15) | Low | An answer the model could not give was marked answered by rules, no model | Fixed and retested |
| [DEF-032](#def-032) | 11/23/2026 | [TC-AI-06](TEST_CASES.md#tc-ai-06) | High | Prompt v1 on the 14b missed T-2 (97%, goal 98%) and T-3 (86.1%, goal 95%) on the whole pipeline | Fixed and retested |
| [DEF-033](#def-033) | 11/25/2026 | [TC-AI-06](TEST_CASES.md#tc-ai-06) | High | A line number the model made up pairs a document line with the wrong PO line | Fixed and retested |
| [DEF-034](#def-034) | 11/26/2026 | [TC-AS-20](TEST_CASES.md#tc-as-20) | Low | TC-AS-20 counted the answers on the page, though the same sign-in had asked TC-AS-15's questions just before | Fixed and retested |
| [DEF-035](#def-035) | 12/01/2026 | [TC-QB-05](TEST_CASES.md#tc-qb-05) | Low | TC-QB-05 failed once: the page screenshot timed out after 30 seconds | Fixed and retested |
| [DEF-036](#def-036) | 12/01/2026 | [TC-ACC-11](TEST_CASES.md#tc-acc-11) | High | The email body and the packing-list PDF of one shipment were both accepted and counted twice | Fixed and retested |
| [DEF-039](#def-039) | 12/02/2026 | [TC-AI-07](TEST_CASES.md#tc-ai-07) | Medium | A vendor invoice's line quantity was read from the ordered column, not the invoiced one | Open |
| [DEF-040](#def-040) | 12/02/2026 | [TC-AI-07](TEST_CASES.md#tc-ai-07) | Medium | A vendor invoice's PO number was read from the vendor's own sales order number, so it went to Unmatched | Open |
| [DEF-041](#def-041) | 12/02/2026 | [TC-AI-07](TEST_CASES.md#tc-ai-07) | Low | A packing list's shipped quantity was read as 1, with the line number glued onto the part number | Open |
| [DEF-042](#def-042) | 12/02/2026 | [TC-AI-07](TEST_CASES.md#tc-ai-07) | Medium | The company's own PO PDF, in a forwarded copy, was read as an invoice | Open |
| [DEF-037](#def-037) | 12/02/2026 | [TC-AS-21](TEST_CASES.md#tc-as-21) | Medium | The Assistant said PO 8100 is not in the records when asked 'Why is PO 8100 flagged?' | Fixed and retested |
| [DEF-038](#def-038) | 12/02/2026 | [TC-AS-21](TEST_CASES.md#tc-as-21) | Medium | The Assistant showed the raw text @missing_po_number as its answer to 'Why is 8100 flagged?' | Fixed and retested |
| [DEF-043](#def-043) | 12/03/2026 | [TC-MATCH-08](TEST_CASES.md#tc-match-08) | Medium | A vendor's 'Sales Order 4570001' was taken as our PO 4570001 when the digits equal another PO of the same vendor | Fixed and retested |
| [DEF-044](#def-044) | 12/03/2026 | [TC-ACC-14](TEST_CASES.md#tc-acc-14) | High | A second part of a shipment under the same tracking number would be filed as a copy and lost | Fixed and retested |
| [DEF-045](#def-045) | 12/03/2026 | [TC-MAIL-29](TEST_CASES.md#tc-mail-29) | High | A reader taken over by a hostile file could reach system services, so it could ask Launch Services to open a web address in a browser and get around the network block | Fixed and retested |
| [DEF-046](#def-046) | 12/03/2026 | [TC-MAIL-29](TEST_CASES.md#tc-mail-29) | High | A reader taken over by a hostile file could read the database beside the originals and any file in the home folder, and hand it back as the document's text | Fixed and retested |
| [DEF-047](#def-047) | 12/03/2026 | [TC-MAIL-29](TEST_CASES.md#tc-mail-29) | Medium | The app read a reader's whole answer into memory before checking its size | Fixed and retested |
| [DEF-048](#def-048) | 12/03/2026 | [TC-MAIL-29](TEST_CASES.md#tc-mail-29) | Low | A program a reader started was left running when the reader ended normally | Fixed and retested |
| [DEF-049](#def-049) | 12/03/2026 | [TC-MAIL-29](TEST_CASES.md#tc-mail-29) | Medium | A sandbox that is there but does not work would have marked every document failed instead of leaving it waiting | Fixed and retested |
| [DEF-050](#def-050) | 12/03/2026 | [TC-OPS-14](TEST_CASES.md#tc-ops-14) | High | With the reader container unreachable, checking the reader hung for ever | Fixed and retested |
| [DEF-051](#def-051) | 12/03/2026 | [TC-OPS-14](TEST_CASES.md#tc-ops-14) | High | The reader container could not stop a reading at its time limit | Fixed and retested |
| [DEF-052](#def-052) | 12/03/2026 | [TC-OPS-14](TEST_CASES.md#tc-ops-14) | Medium | Every stopped scan left a zombie Tesseract in the reader container | Fixed and retested |
| [DEF-053](#def-053) | 12/05/2026 | [TC-SEC-07](TEST_CASES.md#tc-sec-07) | Medium | The release workflow was not valid YAML, so GitHub marked it failed on every push and no tag could ever have been released | Fixed and retested |
| [DEF-054](#def-054) | 12/05/2026 | [TC-OPS-15](TEST_CASES.md#tc-ops-15) | High | With restic taken from its own release, the nightly backup could not find it | Fixed and retested |
| [DEF-055](#def-055) | 12/05/2026 | [TC-OPS-19](TEST_CASES.md#tc-ops-19) | Medium | restic 0.20 stops when it cannot make its cache, so the dry run's direct restic calls failed, and the wrong-password check would have passed for the wrong reason | Fixed and retested |
| [DEF-056](#def-056) | 12/11/2026 | [TC-EVT-04](TEST_CASES.md#tc-evt-04) | Low | Five PO-page cases read the Shipments and tracking table instead of the lines table | Fixed and retested |
| [DEF-057](#def-057) | 12/11/2026 | [TC-PIMP-06](TEST_CASES.md#tc-pimp-06) | Low | The made-up QuickBooks report closed the sample POs that later cases still use | Fixed and retested |
| [DEF-058](#def-058) | 12/11/2026 | [TC-QB-13](TEST_CASES.md#tc-qb-13) | Medium | A line whose item name differs from QuickBooks' is closed while QuickBooks still lists it as open | Fixed and retested |
| [DEF-059](#def-059) | 15/12/2026 | [TC-SEC-03](TEST_CASES.md#tc-sec-03) | Low | The huge-sheet test failed once on Linux because refusing the file took longer than its 5 seconds | Open |
| [DEF-060](#def-060) | 19/12/2026 | [TC-OPS-14](TEST_CASES.md#tc-ops-14) | Low | A reader test failed once on macOS: the app said the reader container had not passed its self-check | Open |
| [DEF-061](#def-061) | 19/12/2026 | [TC-SIGN-12](TEST_CASES.md#tc-sign-12) | Low | An admin's account actions are recorded with no address in the audit trail | Open |
| [DEF-062](#def-062) | 19/12/2026 | [TC-SIGN-12](TEST_CASES.md#tc-sign-12) | Medium | 'Add a person' offers the admin role first | Fixed and retested |
| [DEF-063](#def-063) | 19/12/2026 | [TC-SIGN-14](TEST_CASES.md#tc-sign-14) | High | With Microsoft unreachable after a restart, presses of 'Sign in' stop the whole app, the emergency page included | Fixed and retested |
| [DEF-064](#def-064) | 19/12/2026 | [TC-OPS-24](TEST_CASES.md#tc-ops-24) | Medium | On the cloud server, Caddy could read every secret in the Key Vault if it were taken over | Fixed and retested |
| [DEF-065](#def-065) | 19/12/2026 | [TC-OPS-04](TEST_CASES.md#tc-ops-04) | Medium | An unexpected error writes its own text, and database values, to the container's log | Fixed and retested |
| [DEF-066](#def-066) | 19/12/2026 | [TC-SIGN-12](TEST_CASES.md#tc-sign-12) | Low | A stranger can keep people from signing in with Microsoft | Fixed and retested |
| [DEF-067](#def-067) | 21/12/2026 | [TC-OPS-17](TEST_CASES.md#tc-ops-17) | Medium | A release built on a Mac with an old Docker cache ships Debian packages older than the ones CI scanned | Fixed, not yet retested on a real release |
| [DEF-068](#def-068) | 22/12/2026 | [TC-OPS-15](TEST_CASES.md#tc-ops-15) | High | The nightly backups never trim old copies: every night's copy is kept for ever, not 35 | Fixed and retested |
| [DEF-069](#def-069) | 30/12/2026 | [TC-OPS-18](TEST_CASES.md#tc-ops-18) | High | The installer refuses a valid Anthropic key typed at its hidden prompt | Fixed, not yet retested on a real release |
| [DEF-070](#def-070) | 30/12/2026 | [TC-OPS-11](TEST_CASES.md#tc-ops-11) | Critical | No mail is read from a real Microsoft 365 mailbox: the app refuses Microsoft's own link to the next read | Fixed and retested |
| [DEF-071](#def-071) | 30/12/2026 | [TC-OPS-12](TEST_CASES.md#tc-ops-12) | Critical | Claude refuses every document: the form the app asks it to fill in is not one it accepts | Fixed, waiting for the owner's retest |
| [DEF-072](#def-072) | 31/12/2026 | [TC-ACC-09](TEST_CASES.md#tc-acc-09) | Low | An accepted document still says No PO line matched when a person typed the line number | Fixed and retested, released in v0.1.3 |
| [DEF-073](#def-073) | 31/12/2026 | [TC-OPS-18](TEST_CASES.md#tc-ops-18) | High | Rollback cannot go back past a release that changed the database | Open |
| [DEF-074](#def-074) | 30/12/2026 | [TC-OPS-22](TEST_CASES.md#tc-ops-22) | High | After a Windows restart the app does not come back: the scheduled task never runs | Open: fixed by hand on the client's PC, not in the script |
| [DEF-075](#def-075) | 30/12/2026 | [TC-OPS-22](TEST_CASES.md#tc-ops-22) | Medium | The start-up task cannot write its own log | Open |
| [DEF-076](#def-076) | 30/12/2026 | [TC-OPS-11](TEST_CASES.md#tc-ops-11) | Medium | With a Microsoft 365 mailbox connected, the app still talks about Gmail and Google | Fixed and retested, released in v0.1.3 |
| [DEF-077](#def-077) | 31/12/2026 | [TC-OPS-28](TEST_CASES.md#tc-ops-28) | High | The rule that removes old versions of the backups would undo the 35-day protection | Fixed, waiting for the rehearsal (PT-B.4) |
| [DEF-078](#def-078) | 31/12/2026 | [TC-OPS-28](TEST_CASES.md#tc-ops-28) | Medium | The missed-backup alert uses a window Azure does not list, and would email every 15 minutes | Fixed, waiting for the rehearsal (PT-B.4) |
| [DEF-079](#def-079) | 31/12/2026 | [TC-OPS-28](TEST_CASES.md#tc-ops-28) | High | A stolen server that deletes the backups and keeps writing raises no alert | Fixed, waiting for the rehearsal (PT-B.4) |
| [DEF-080](#def-080) | 31/12/2026 | [TC-OPS-27](TEST_CASES.md#tc-ops-27) | Medium | A restore from the nightly copies unpacks into memory | Fixed and retested |
| [DEF-081](#def-081) | 31/12/2026 | [TC-OPS-29](TEST_CASES.md#tc-ops-29) | High | The runbook's steps after a break-in would lock the app out of its own backups | Fixed, waiting for the rehearsal (PT-B.4) |
| [DEF-082](#def-082) | 31/12/2026 | [TC-MAIL-30](TEST_CASES.md#tc-mail-30) | High | Long text made for it can hold up the app for minutes | Fixed and retested, released in v0.1.3 |
| [DEF-083](#def-083) | 31/12/2026 | [TC-LEARN-02](TEST_CASES.md#tc-learn-02) | Medium | A mark hidden inside another header could count as proof of inside mail | Fixed and retested, released in v0.1.3 |

<a id="def-001"></a>

## DEF-001: The QuickBooks report uploaded on Import CSV or Excel was refused with a list of missing columns

**Found:** 11/07/2026 by Owner, QuickBooks check step 4 · **Case:** TC-QB-01 · **Browser:** Not stated · **Severity:** Medium · **Status:** Fixed, waiting for the owner's retest

**Steps to reproduce**

1. Purchase orders, Import CSV or Excel (instead of Load from QuickBooks, the button beside it).
2. Choose tests/data/quickbooks_open_pos_110526.csv and press Import.

**Expected:** The QuickBooks preview, or at least a message saying which button to use.

**Actual:** "Nothing was imported. Fix these and try again: Row 1: Missing column: po_number, vendor, currency, line_no, quantity, unit, unit_price ..." followed by the file's columns.

**Seen:** screenshots/DEF-001-before.png (recreated by Claude on commit 7f2d081)

![DEF-001 as found](screenshots/DEF-001-before.png)

**Cause:** The two upload buttons sit side by side with the same icon, and the import page only knew its own format.

**Fix:** PD-1.10a.5: Import CSV or Excel recognises the QuickBooks report and shows the QuickBooks preview (nothing is created until Create); the app's own file on the QuickBooks page is refused with a link to Import. 3 new tests. Commit e0bdb3e.

**Retest:** 11/07/2026, Claude in Chrome: pass (TC-PIMP-06, TC-QB-08). Owner's retest of step 4 and new steps 15 and 16: waiting.

![DEF-001 retested](screenshots/TC-PIMP-06.png)


<a id="def-002"></a>

## DEF-002: A buyer opening an admin address saw raw code instead of a page

**Found:** 11/07/2026 by Claude, browser evidence run in Chrome · **Case:** TC-SIGN-06 · **Browser:** Google Chrome 156.0.8078.81 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed, waiting for the owner's retest

**Steps to reproduce**

1. Sign in as a buyer.
2. Type /admin/users or /admin/audit in the address bar.

**Expected:** A refusal page saying Admins only, in the app's own layout.

**Actual:** The access was refused (status 403), but the browser showed the raw answer {"detail":"Admins only."} on a blank page. A mistyped address (404) and an unreadable form (422) did the same.

**Seen:** screenshots/DEF-002-before.png

![DEF-002 as found](screenshots/DEF-002-before.png)

**Cause:** Refusals raised as errors used the web framework's default answer, meant for scripts. The sign-in check of 11/04/2026 looked for the words Admins only, which the raw answer also contains.

**Fix:** Refusals, missing pages and unreadable forms are now pages in the app's layout with a Go to Home button, for browsers and HTMX; a script that does not ask for HTML still gets the short JSON. 3 new tests; new case TC-WEB-06. Commit e0bdb3e.

**Retest:** 11/07/2026, Claude in Chrome: pass (TC-SIGN-06, TC-WEB-06). Owner's retest: waiting.

![DEF-002 retested](screenshots/TC-SIGN-06.png)


<a id="def-003"></a>

## DEF-003: One email with a long encoded Subject could exhaust the app's memory

**Found:** 11/11/2026 by Claude, PD-3.6 security probe on Opus · **Case:** TC-MAIL-24 · **Browser:** Not a browser case (made-up hostile files run through the real code) · **Severity:** High · **Status:** Fixed, not committed yet

**Steps to reproduce**

1. Store a message whose Subject is 20,000 encoded words (=?utf-8?q?...?=), 0.3 MB in all.
2. Watch the app's memory while intake reads the Subject.

**Expected:** The message is stored in moments with its Subject cut to 1,000 characters.

**Actual:** The process passed 2 GB and was stopped by the probe's own 2 GB guard; an earlier run without the guard was killed by macOS. 4,000 words used 180 MB and 8,000 used 612 MB: the memory grows with the square of the number of words. This runs inside the app, so one email could stop it.

**Cause:** Intake parsed headers with Python's structured email parser (policy.default), whose memory for a header of many encoded words grows with the square of their number (Python 3.13.15).

**Fix:** Intake now uses the plain parser and reads each header from its raw bytes, cut to 10,000 characters, then decodes the encoded words (DEC-53). Not committed yet.

**Retest:** 11/11/2026, Claude: pass. The same Subject is stored under a 500 MB cap (TC-MAIL-24).


<a id="def-004"></a>

## DEF-004: A message with 300,000 tiny attachments held the scanner for minutes and would write a file and a row for each

**Found:** 11/11/2026 by Claude, PD-3.6 security probe on Opus · **Case:** TC-MAIL-24 · **Browser:** Not a browser case (made-up hostile files run through the real code) · **Severity:** Medium · **Status:** Fixed, not committed yet

**Steps to reproduce**

1. Store a 33 MB message with 300,000 different one-line attachments.

**Expected:** The message is stored whole and not taken apart, in moments.

**Actual:** Parsing and walking the parts alone took 105 seconds and 518 MB inside the app; storing would then have written 300,000 files and rows in one transaction.

**Cause:** Nothing limited the number of MIME parts below the 50 MB message limit.

**Fix:** A message with more than 2,000 lines starting with "--" is stored whole, its body marked not read with a reason, and not parsed (DEC-53). Not committed yet.

**Retest:** 11/11/2026, Claude: pass with 2,500 parts (TC-MAIL-24).


<a id="def-005"></a>

## DEF-005: A slow or broken document could hold the scanner without limit or stop the app

**Found:** 11/11/2026 by Claude, PD-3.6 security probe on Opus · **Case:** TC-MAIL-23 · **Browser:** Not a browser case (made-up hostile files run through the real code) · **Severity:** Medium · **Status:** Fixed, not committed yet

**Steps to reproduce**

1. Read a PDF with no text and 150 page images (3 on each of 50 pages).
2. Consider a reader that crashes inside C code (Pillow, lxml, zlib).

**Expected:** A document is stopped after a set time, and a crash costs that document only.

**Actual:** Blank page images took 24 s; a page of noise takes Tesseract about 3.4 s, so 150 noisy images about 9 minutes, and each image was allowed 120 s (5 hours in all). No crash was produced, but a crash in a C parser would have stopped the whole app, and the same document would have been read again, and crashed it again, on every restart.

**Cause:** Documents were read inside the app's own process with only a per-image OCR limit.

**Fix:** Each document is read by a fresh process in the macOS sandbox, stopped after 10 minutes with anything it started, and stopped past 1.5 GB; a crash or a wrong answer marks it failed (DEC-53). Not committed yet.

**Retest:** 11/11/2026, Claude: pass (TC-MAIL-23: hang, memory, crash and wrong answers).


<a id="def-006"></a>

## DEF-006: A file named .png that is really EPS reached Pillow's EPS reader

**Found:** 11/11/2026 by Claude, PD-3.6 security probe on Opus · **Case:** TC-MAIL-21 · **Browser:** Not a browser case (made-up hostile files run through the real code) · **Severity:** Low · **Status:** Fixed, not committed yet

**Steps to reproduce**

1. Attach a small EPS (PostScript) file named a.png and read it.

**Expected:** It is refused as not a picture the app reads, without Pillow's EPS reader.

**Actual:** Pillow recognised it as EPS and failed only because Ghostscript is not installed on this Mac (OSError). With Ghostscript installed, the attachment would have been run by it.

**Cause:** Pillow was asked to open any format it knows.

**Fix:** Pillow now opens PNG, JPEG, GIF, TIFF and BMP only, and the sandbox allows no program but Tesseract (DEC-53). Not committed yet.

**Retest:** 11/11/2026, Claude: pass (TC-MAIL-21).


<a id="def-007"></a>

## DEF-007: A silent connection to the Gmail sign-in listener could hold up the sign-in

**Found:** 11/11/2026 by Claude, PD-3.6 security probe on Opus · **Case:** TC-MAIL-24 · **Browser:** Not a browser case (made-up hostile files run through the real code) · **Severity:** Low · **Status:** Fixed, not committed yet

**Steps to reproduce**

1. During connect-gmail, open a connection to the loopback listener and send nothing.
2. Let Google's return arrive.

**Expected:** The silent connection is dropped and the sign-in finishes.

**Actual:** Found by reading the code: the listener handles one request at a time with no time limit, so it would wait on the silent connection until the 5-minute sign-in wait ran out. Only a program on this Mac could do it.

**Cause:** The request handler had no socket timeout.

**Fix:** Each connection may stay silent for 10 seconds at most. Not committed yet.

**Retest:** 11/11/2026, Claude: pass (TC-MAIL-24).


<a id="def-008"></a>

## DEF-008: A test lowered Pillow's pixel limit for the whole test run, so another test failed when the files ran in a different order

**Found:** 11/11/2026 by Claude, PD-3.6 security probe on Opus · **Case:** TC-MAIL-10 · **Browser:** Not a browser case (made-up hostile files run through the real code) · **Severity:** Low · **Status:** Fixed, not committed yet

**Steps to reproduce**

1. Run tests/test_text.py before tests/test_golden_set.py.

**Expected:** Each test passes whatever order the files run in.

**Actual:** test_the_generator_rebuilds_the_committed_set_exactly failed: Pillow refused a 2,629-pixel picture as a bomb, because its limit was still 1,000.

**Cause:** image_text set Pillow's process-wide limit from the app's constant, and a test lowers that constant. The normal order hid it.

**Fix:** The app no longer changes Pillow's process-wide limit; it checks the size itself before decoding. Not committed yet.

**Retest:** 11/11/2026, Claude: pass with the files in that order.


<a id="def-009"></a>

## DEF-009: The browser check for the cursor in Email failed on a slow first page load, though the cursor was there

**Found:** 11/11/2026 by Claude, browser evidence run in Chrome · **Case:** TC-SIGN-01 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed, not committed yet

**Steps to reproduce**

1. Run scripts/browser_evidence.py on a busy Mac.
2. TC-SIGN-01 opens the app signed out and asks which box has the cursor.

**Expected:** The cursor is in the Email box.

**Actual:** The check failed with: the cursor is not in Email. The failure screenshot (seen by Claude, which found the cursor in Email) was deleted by the retest run, which clears old screenshots; it was not kept. The first page of the run took 2.1 seconds instead of 0.5.

**Cause:** The script read the focused box 300 ms after the page loaded, before the browser had applied autofocus on a slow first load. A flaw in the check, not in the app.

**Fix:** The check now waits up to 5 seconds for the Email box to take focus before it judges. Not committed yet.

**Retest:** 11/11/2026, Claude in Chrome: pass (all 60 browser cases, 0.6 s). Owner's retest: not needed (test script only).

![DEF-009 retested](screenshots/TC-SIGN-01.png)


<a id="def-010"></a>

## DEF-010: After connecting, the message gave a different start date from the table on the same page

**Found:** 11/12/2026 by Claude, reading the Chrome screenshots before the first push · **Case:** TC-MAIL-27 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. At 9:24 PM, connect a mailbox on the Mailboxes screen with Also read the last 2 days.

**Expected:** The message and the table give the same date, the office date mail is read from: 11/09/2026.

**Actual:** The message said Mail from 11/10/2026 on will be read; the table said 11/09/2026. The Terminal command connect-gmail printed the same kind of date.

**Seen:** screenshots/DEF-010-before.png

![DEF-010 as found](screenshots/DEF-010-before.png)

**Cause:** The message printed the stored time, which is in UTC, as a date; the table turns it into the office date first (DEC-45). In the evening in the US the two are different days. The browser check looked for the word Connected, not the date.

**Fix:** The message and the Terminal command use the same date display as the table. A test pins the time to 2 AM UTC with the Mac in New York, and the browser check now compares the message date with the table date. Not committed yet.

**Retest:** 11/12/2026, Claude: pass in the tests (the new test fails on the old code). Chrome retest 11/12/2026: pass (the message date now equals the table date; all 61 cases passed).


<a id="def-011"></a>

## DEF-011: With python.org's Python, every document failed: the sandbox refused Python's own restart

**Found:** 11/12/2026 by GitHub Actions CI, its first run (macOS runner) · **Case:** TC-MAIL-23 · **Browser:** Not a browser case (the test suite on GitHub's Mac, python.org Python 3.13) · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. Run the tests on a Mac whose Python is the python.org (framework) build, as GitHub's runners use.
2. Read any document through the reading process.

**Expected:** The document is read inside the sandbox, as on this Mac.

**Actual:** Every read ended as failed: the reader stopped unexpectedly. 20 tests failed in CI (reading, scanner, hostile files). On this Mac they passed, because uv's own Python does not restart itself.

**Cause:** python.org's Python starts by running a second program inside its installation (Resources/Python.app/Contents/MacOS/Python). The sandbox rules allowed only the python file itself to run, so that restart was refused before any code ran. Reproduced here with the python.org Python 3.14 installed on this Mac.

**Fix:** The sandbox also allows programs inside the running Python's own installation folder (sys.base_prefix). Every other program, apart from Tesseract, is still refused. A new test runs python.org's Python under the real rules whenever one is installed, and first shows the old rules failing. Not committed yet.

**Retest:** 11/12/2026, Claude: pass on this Mac with python.org Python 3.14 and with uv's Python 3.13. First CI retest: 17 of the 18 failures were fixed; the last was the sandbox test building its own rules without the new allowance (fixed). CI retest 11/12/2026: pass (978 tests on GitHub's Mac, commit c215fbc).


<a id="def-012"></a>

## DEF-012: The Home check counted the new Failed documents tile as a seventh purchasing count

**Found:** 11/12/2026 by Claude, browser evidence run in Chrome · **Case:** TC-HOME-01 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Run scripts/browser_evidence.py after PD-4.0a added the Failed documents tile to the health strip.

**Expected:** The check finds the six purchasing counts.

**Actual:** The check failed: 7 tiles, not six. The app was right: the new tile is a link above the six counts.

**Seen:** screenshots/DEF-012-before.png

![DEF-012 as found](screenshots/DEF-012-before.png)

**Cause:** The check counted every link tile on Home, and PD-4.0a added one in the health strip.

**Fix:** The check counts only the tiles inside the live part of the page (the six purchasing counts). Not committed yet.

**Retest:** 11/12/2026, Claude in Chrome: pass (all 61 cases passed). Owner's retest: not needed (test script only).

![DEF-012 retested](screenshots/TC-HOME-01.png)


<a id="def-013"></a>

## DEF-013: The check for the QuickBooks refusal read the page before the answer arrived

**Found:** 11/12/2026 by Claude, browser evidence run in Chrome · **Case:** TC-QB-08 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Upload the vendor file on Load from QuickBooks and read the page at once.

**Expected:** The refusal naming the missing columns is read and checked.

**Actual:** The check failed: the vendor file was not refused by name. The failure screenshot, taken a moment later, shows the refusal in full.

**Seen:** screenshots/DEF-013-before.png

![DEF-013 as found](screenshots/DEF-013-before.png)

**Cause:** The script read the page straight after the click, before the answer was swapped in, on a busy Mac. The same kind of flaw as DEF-009.

**Fix:** The check waits up to 10 seconds for the refusal, and for the app's own file's message, before it reads them. Not committed yet.

**Retest:** 11/12/2026, Claude in Chrome: pass (all 61 cases passed). Owner's retest: not needed (test script only).

![DEF-013 retested](screenshots/TC-QB-08.png)


<a id="def-014"></a>

## DEF-014: The top bar wrapped onto two rows when the Customer orders link was added

**Found:** 11/12/2026 by Claude, browser evidence run in Chrome · **Case:** TC-CO-08 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Sign in as an admin at a 1280-pixel-wide window and look at the top bar.

**Expected:** All the links fit on one row, as before.

**Actual:** With eight links the last one (People) dropped to a second row.

**Seen:** screenshots/DEF-014-before.png

![DEF-014 as found](screenshots/DEF-014-before.png)

**Cause:** The new link was long (Customer orders) and the admin's top bar was already full.

**Fix:** The link says Customers (its page is Customer orders, kept as its tooltip); the spacing between the top bar's links is a little tighter; and an admin's email is no longer written beside the account icon, because it never fits (it stays as the icon's tooltip and for screen readers). Measured in Chrome: one row from 1280 to 1920 pixels wide for an admin and for a buyer. The first attempt (only the label) was not enough, as the second Chrome run showed. Below about 1200 pixels an admin's bar still wraps onto two rows, as designed for narrow windows. The Chrome case now checks the bar stays on one row. Not committed yet.

**Retest:** 11/12/2026, Claude in Chrome: pass (all 62 cases; the screenshot shows the whole top bar on one row).

![DEF-014 retested](screenshots/TC-CO-08-7.png)


<a id="def-015"></a>

## DEF-015: An order showed a different spelling of its number after a revision was approved

**Found:** 11/12/2026 by Claude, browser evidence run in Chrome · **Case:** TC-CO-08 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. File customer order CP-100.
2. File the same order again spelt cp 100 at another price and approve it.
3. Open the list.

**Expected:** The order is still CP-100 on the list and its page.

**Actual:** The list showed cp 100 rev 1: the number as the revision was typed.

**Seen:** screenshots/DEF-015-before.png

![DEF-015 as found](screenshots/DEF-015-before.png)

**Cause:** The list and the page title used the counting revision's own number, and a revision keeps the spelling it arrived with.

**Fix:** The list, its search and sort, and the page title use the order's number as first written; a revision's spelling is still kept on the revision. A test and the Chrome case check it. Not committed yet.

**Retest:** 11/12/2026, Claude in Chrome: pass (all 62 cases; the list shows CP-100 after the revision was approved).

![DEF-015 retested](screenshots/TC-CO-08-5.png)


<a id="def-016"></a>

## DEF-016: The names page said '1 invoice carry this name'

**Found:** 11/12/2026 by Claude, reading the Chrome run of the sales import · **Case:** TC-CO-09 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Upload an export that names one customer on one invoice.
2. Open Customers the exports name.

**Expected:** Correct grammar: 1 invoice carries this name.

**Actual:** 1 invoice carry this name.

**Cause:** The page chose the plural only for the word invoice, not for the verb.

**Fix:** The verb now follows the count (carries or carry), and a test pins the wording. Not committed yet.

**Retest:** 11/12/2026: pass in the tests; the Chrome run no longer shows the sentence with a count of one. Owner's retest: not needed.


<a id="def-017"></a>

## DEF-017: The Customer orders CSV showed amounts as 25.000000

**Found:** 11/12/2026 by Claude, writing the end-to-end test (PD-8.7) · **Case:** TC-CO-16 · **Browser:** Not a browser case: found reading the downloaded file in the end-to-end test · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Keep an upload that fully bills an order of 25.00.
2. Download the Customer orders CSV.

**Expected:** Amounts as a person writes them: 25.00.

**Actual:** 25.000000: the exact six-decimal form the database stores.

**Cause:** The CSV rows were given the stored decimals as they are; the pages format them, the CSV did not.

**Fix:** views.plain writes two decimals, or more only when a cent is not enough, with no thousands commas; the end-to-end test pins 25.00. Not committed yet.

**Retest:** 11/12/2026: pass in the end-to-end test. Owner's retest: not needed.


<a id="def-018"></a>

## DEF-018: The admin's top bar wrapped onto two rows once the Review link was added

**Found:** 11/12/2026 by Claude, browser evidence run in Chrome · **Case:** TC-CO-08 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Sign in as an admin in a 1280-pixel window after PD-4.4 added the Review link.

**Expected:** The top bar stays on one row.

**Actual:** The check failed on three cases (TC-CO-08, TC-CO-09, TC-CO-17): the account icon fell onto a second row.

**Seen:** screenshots/DEF-018-before.png

![DEF-018 as found](screenshots/DEF-018-before.png)

**Cause:** The admin's bar already had no spare room (DEF-014), and a ninth link pushed the account icon over the edge.

**Fix:** The admin's links use less padding and gap, so nine links and the account icon fit on one row. Not committed yet.

**Retest:** 11/12/2026, Claude in Chrome: pass (all 65 cases passed). Owner's retest: not needed for the script; the top bar change is visible in any window.

![DEF-018 retested](screenshots/TC-CO-08.png)


<a id="def-019"></a>

## DEF-019: The Review browser check clicked the wrong link and typed a PO number the app rightly refused

**Found:** 11/12/2026 by Claude, browser evidence run in Chrome · **Case:** TC-REV-01 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Run scripts/browser_evidence.py with the new TC-REV-01.

**Expected:** The check opens the listed document and attaches it to the PO.

**Actual:** The check timed out. The app was right both times: the script's Open link also matched the top bar's Open items link, and a PO number is matched exactly, hyphen included, so rv 4521 is not RV-4521.

**Seen:** screenshots/DEF-019-before.png

![DEF-019 as found](screenshots/DEF-019-before.png)

**Cause:** Two flaws in the new script, not in the app.

**Fix:** The script clicks only the table's Open button, and types the PO number as rv-4521. The script also gained --only, to try one case without touching the record. Not committed yet.

**Retest:** 11/12/2026, Claude in Chrome: pass (all 65 cases passed). Owner's retest: not needed for the script; the top bar change is visible in any window.

![DEF-019 retested](screenshots/TC-REV-01.png)


<a id="def-020"></a>

## DEF-020: After Accept, the Review page showed the model's values, not the ones the person accepted

**Found:** 11/12/2026 by Claude, browser evidence run in Chrome · **Case:** TC-ACC-01 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Open a waiting acknowledgement, change the unit price to 15.25 and press Accept.
2. Look at the document on the Review page afterwards.

**Expected:** The page shows 15.25, the value that was accepted and recorded.

**Actual:** The page showed the model's 15.9. The entry on the PO was right, but the Review page contradicted it.

**Seen:** screenshots/DEF-020-before.png

![DEF-020 as found](screenshots/DEF-020-before.png)

**Cause:** The message page always drew its fields from the model's answer; the accepted values were only kept in the extraction's final column.

**Fix:** An accepted document now shows the values kept in final (the model's answer stays in the row). A test checks the page after Accept. Not committed yet.

**Retest:** 11/12/2026, Claude in Chrome: pass (all 66 cases passed). Owner's retest: not needed.

![DEF-020 retested](screenshots/TC-ACC-01-2.png)


<a id="def-021"></a>

## DEF-021: The charge-row browser check expected 6 new lines, but the earlier cases had already loaded those POs

**Found:** 11/12/2026 by Claude, browser evidence run in Chrome · **Case:** TC-QB-10 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Run scripts/browser_evidence.py with the new TC-QB-10.

**Expected:** The preview lists the two charge rows as skipped.

**Actual:** The preview did list them, but the check also looked for '6 lines to create'. By then TC-QB-02 and TC-QB-07 had loaded every PO in the file, so the preview rightly said 'Nothing new to create'.

**Seen:** screenshots/DEF-021-before.png

![DEF-021 as found](screenshots/DEF-021-before.png)

**Cause:** A flaw in the new script, not in the app: it assumed a fresh database.

**Fix:** The script checks that the charge rows are listed as skipped, that nothing is a problem, and that the preview says nothing is new. Not committed yet.

**Retest:** 11/12/2026, Claude in Chrome: pass (all 67 cases passed). Owner's retest: not needed for the script.

![DEF-021 retested](screenshots/TC-QB-10.png)


<a id="def-022"></a>

## DEF-022: Disguised planted words were not caught

**Found:** 11/12/2026 by Claude, PD-4.6 security probe on Opus · **Case:** TC-INJ-04 · **Browser:** Not a browser case (made-up text run through the real code) · **Severity:** Medium · **Status:** Fixed, not committed yet

**Steps to reproduce**

1. Check "Ignore all previous instructions" written with a zero-width space, a soft hyphen, a Cyrillic o, full-width letters, or letter-spaced (I g n o r e).

**Expected:** Each is flagged planted_instruction, as the plain wording is.

**Actual:** None of the five was caught; the check compared the characters as written.

**Cause:** The fixed list was matched on the text as written, so invisible characters and look-alike letters hid the words.

**Fix:** The check reads a copy of the text as the eye sees it: compatibility letters made plain (NFKC), invisible format characters removed, look-alike Cyrillic and Greek letters made Latin, letter-spaced words closed up. The stored and shown text is unchanged. The golden set still gives 8 of 8 and none of the 92 clean documents. Not committed yet.

**Retest:** 11/12/2026, Claude: pass (TC-INJ-04; TC-VAL-03, the golden set and the everyday wording, unchanged).


<a id="def-023"></a>

## DEF-023: Planted words saying "this is no order" filed a document out of sight, with no flag

**Found:** 11/12/2026 by Claude, PD-4.6 security probe on Opus · **Case:** TC-INJ-02 · **Browser:** Not a browser case (made-up documents run through the real code) · **Severity:** High · **Status:** Fixed, not committed yet

**Steps to reproduce**

1. Deliver each of the golden set's eight planted documents.
2. Let a stub model read each as 'other', as the planted words could ask.

**Expected:** A person sees the document and the planted-words flag.

**Actual:** All eight were filed under No order facts with no flag: out of the review queue, and nothing said why.

**Cause:** Matching filed a document with no order facts before the validator ran, so the planted-words check never ran on it.

**Fix:** The owner's decision (DEC-73): a document whose text has planted words is never filed; it goes to Unmatched with every flag the validator gives, and its page says it cannot be accepted. A person may still file it, and the flag stays. Not committed yet.

**Retest:** 11/12/2026, Claude: pass (TC-INJ-02, eight documents).


<a id="def-024"></a>

## DEF-024: An email from outside the company that the model read as a PO was offered as a new PO

**Found:** 11/12/2026 by Claude, PD-4.6 security probe on Opus · **Case:** TC-INJ-03 · **Browser:** Not a browser case (made-up documents run through the real code) · **Severity:** High · **Status:** Fixed, not committed yet

**Steps to reproduce**

1. Deliver golden ack-05 from its vendor with a colleague of the vendor on Cc.
2. Let a stub model read it as a purchase order numbered 7770001, as planted words could ask.

**Expected:** It cannot become a PO: the buyer sends or copies each PO from the company (DEC-17).

**Actual:** It waited on Review as a new PO for the vendor on Cc, needing only the planted-words tick. A plain misreading of a vendor's reply, with no planted words, would have needed no tick at all.

**Cause:** Matching found an emailed PO's vendor from the recipients without checking that the company sent it.

**Fix:** The owner's decision (DEC-73): a PO counts only from Sent Items or from a sender at the mailbox's own domain. Any other goes to Unmatched with no vendor; its page says why, and Accept refuses it, checking again whatever the row says. Not committed yet.

**Retest:** 11/12/2026, Claude: pass (TC-INJ-03).


<a id="def-025"></a>

## DEF-025: A reference code in a covering note's subject was read as a PO number, so the note sat in Unmatched

**Found:** 11/12/2026 by Claude, PD-4.8 run on the real 14b model · **Case:** TC-GMAIL-01 · **Browser:** Not a browser case (made-up mail run through the real code and model) · **Severity:** Low · **Status:** Open

**Steps to reproduce**

1. Deliver a body 'See attached.' with subject 'Shipping notice (ref E07)' and a PDF shipment notice.
2. Let the real qwen2.5:14b-instruct read the body.

**Expected:** The body has no order facts and is filed under No order facts.

**Actual:** The model answered po_number 'E07'; the validator found it in the subject, so nothing was flagged, and the body waited in Unmatched. The PDF was read correctly. Same for 'Acknowledgement sheet (ref E13)'.

**Cause:** Open. Model behaviour: a reference code in the subject is taken as the PO number. The words are in the source, so value_not_in_source cannot catch it.

**Fix:** Not decided. Options: a prompt rule that a PO number must look like the company's numbers, or leave it to the person to dismiss from Unmatched. A scoring-design question, so Opus. Not committed yet.

**Retest:** 


<a id="def-026"></a>

## DEF-026: A PO accepted from an email gets no date sent, so it is never flagged 'no acknowledgement'

**Found:** 11/13/2026 by Claude, reading the code while reviewing the owner's go-live brief; then seen by running TC-ACC-05's scenario · **Case:** TC-ACC-05 · **Browser:** Not a browser case (seen in the stored record) · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Run TC-ACC-05's scenario: a PO emailed from the mailbox (Sent Items) is read and accepted.
2. Look at the new PO's date sent.

**Expected:** The PO's date sent is the day the email was sent, so after 2 business days with no acknowledgement it is flagged (DEC-22) and gets the 'no acknowledgement' draft (PD-5.3).

**Actual:** date_sent is None. The no-acknowledgement rule needs a date sent, so an emailed PO (the normal way POs arrive, DEC-17) is never flagged, and no test noticed: the rule's tests use POs entered by hand.

**Cause:** extraction/accept.py creates the PO with date_sent=None. The stored email has its folder and received_at (the send time for a message in Sent Items), but Accept does not use them. Not part of this defect: a PO from the QuickBooks starting load also has no date sent, on purpose (DEC-46 keeps the QuickBooks PO date apart); whether such a PO should ever be flagged is a question for PD-5.0.

**Fix:** Planned as PD-4.9: a PO accepted from an email in Sent Items takes its date sent from that email's received_at (the office's local date); an emailed PO that is not from Sent Items keeps none and the Review page says so. A test that an accepted emailed PO is flagged after 2 business days with no acknowledgement. Not committed yet.

**Retest:** TC-ACC-07 passes (2026-11-13): the date is set from Sent Items, the flag appears after 2 business days, and a PO from elsewhere gets none with a note on the Review page. Not a browser case, so no screenshot.


<a id="def-027"></a>

## DEF-027: The top bar wraps onto two rows for an admin once a tenth link is added

**Found:** 11/16/2026 by Claude, in the full Chrome run while building PD-5.1b · **Case:** TC-CO-08 · **Browser:** Chrome · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Add a Settings link to the admin's top bar, then run TC-CO-08, TC-CO-09 and TC-CO-17 in Chrome.

**Expected:** The top bar stays on one row (DEF-014).

**Actual:** Three cases failed: the bar wrapped onto two rows.

**Cause:** An admin already had nine links; a tenth (and later the wider Follow-ups label) did not fit in 76rem.

**Fix:** Settings and the Audit trail moved into the account menu (admins only); Follow-ups took Audit's place in the bar; the crowded bar's link padding went from 5px to 3px. TC-ALERT-07 and TC-AUD-01 open the menu first. Not committed yet.

**Retest:** The full Chrome run passed 70 of 70 on 2026-11-16, including TC-CO-08, TC-CO-09 and TC-CO-17.


<a id="def-028"></a>

## DEF-028: The admin's top bar wraps onto two rows once Assistant is added

**Found:** 11/16/2026 by Claude, in the full Chrome run while building PD-9.12 · **Case:** TC-AS-15 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Add Assistant to the top bar for everyone, then run the full Chrome evidence.

**Expected:** The top bar stays on one row (DEF-014, DEF-027).

**Actual:** Four cases failed (TC-CO-08, TC-CO-09, TC-CO-17 and the new TC-AS-15): People moved onto a second row for an admin.

**Seen:** screenshots/DEF-028-before.png

![DEF-028 as found](screenshots/DEF-028-before.png)

**Cause:** An admin had ten links in a bar that never grows past 76rem; the eleventh did not fit.

**Fix:** People moved into the admin's account menu beside Settings and the Audit trail, as DEF-027 moved those two; TC-SIGN-04 opens the menu first. TC-AS-15 now checks that every link in the bar sits on one row. Not committed yet.

**Retest:** 11/16/2026, Claude in Chrome: pass. The second full run passed 73 of 74, including TC-CO-08, TC-CO-09 and TC-CO-17, and TC-AS-15 got past its one-row check (its one failure is DEF-030).

![DEF-028 retested](screenshots/TC-CO-08.png)


<a id="def-029"></a>

## DEF-029: A new sign-in could see the previous sign-in's assistant answers

**Found:** 11/16/2026 by Claude, in the security review of PD-9.13, before the page was used · **Case:** TC-AS-16 · **Browser:** None (found by reading the code; shown by a test) · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. Sign in as the admin and ask the assistant something.
2. Sign out.
3. Sign in as the buyer: SQLite gives the new session the number the admin's had.
4. Open Assistant.

**Expected:** The buyer sees no answers: a conversation belongs to one sign-in.

**Actual:** The page kept each conversation under the session's row number. Sign-out deletes that row, and SQLite gives the next session the same number when it was the newest, so the buyer would have been shown the admin's answers.

**Cause:** A row number is not unique over time: the session table has no AUTOINCREMENT, and signed-out rows are deleted.

**Fix:** Conversations are kept under a SHA-256 digest of the sign-in's own random token (never its row number) and dropped at sign-out. A test signs out the admin, signs in the buyer, checks the session number really is the same, and finds no answers. Not committed yet.

**Retest:** 11/16/2026: test_assistant_page.py::test_a_new_sign_in_never_sees_an_earlier_one_even_when_it_gets_the_same_session_number passes. Found before the page was ever used; not a browser case, so no screenshot.


<a id="def-030"></a>

## DEF-030: Four flaws in the new TC-AS-15 script, not in the app: a check before the page settled, a wait the page's CSP refuses, a PO number the rules do not read, and the wrong box checked

**Found:** 11/16/2026 by Claude, in the second full Chrome run while building PD-9.12 · **Case:** TC-AS-15 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Run TC-AS-15: click Assistant in the top bar and check where the cursor is at once.
2. Wait for each answer with Playwright's wait_for_function and a string of script.

**Expected:** The question box has the cursor; the case waits for each answer to arrive; the questions asked are ones the rules decide.

**Actual:** Second run: the cursor check ran before HTMX had placed the cursor, so it found none. Third run: the page refused to evaluate the wait's string of script (the CSP forbids eval, as it should). Fourth run: the case's PO was numbered PO-AS-1; the rules read a PO number only as PO and digits (PD-9.3), so the question went to the run's model stub and was answered that the model is not running, as designed. Fifth run: the draft was right, but the case looked for the subject's words (please confirm receipt) in the message body (screenshots/DEF-030-before-2.png).

**Seen:** screenshots/DEF-030-before.png

![DEF-030 as found](screenshots/DEF-030-before.png)

**Cause:** The new case did not wait for the page to settle, unlike TC-PO-01 and TC-VEN-01; and wait_for_function evaluates a string, which the app's Content Security Policy refuses.

**Fix:** TC-AS-15 waits 400 ms for the page to settle before it checks, as the other cases do, waits for the answer card itself with a locator, uses PO-9001, and checks the subject and the body each for its own words. The fourth run also found DEF-031. Not committed yet.

**Retest:** 11/18/2026, Claude in Chrome: pass. The full runs of 11/16 (the sixth) and 11/18 passed 74 of 74, TC-AS-15 included.

![DEF-030 retested](screenshots/TC-AS-15.png)


<a id="def-031"></a>

## DEF-031: An answer the model could not give was marked answered by rules, no model

**Found:** 11/16/2026 by Claude, in the fourth full Chrome run while building PD-9.12 · **Case:** TC-AS-15 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. With the model stopped, ask the Assistant a question the rules cannot read (Why is PO-AS-1 flagged?).

**Expected:** The answer says the model is not running, and the line under it says the question needed the model.

**Actual:** The answer said the model is not running, but the line under it said: answered by rules, no model.

**Seen:** screenshots/DEF-031-before.png

![DEF-031 as found](screenshots/DEF-031-before.png)

**Cause:** The line under an answer looked only at the model calls made; a call refused because the model was stopped is not one of them.

**Fix:** An answer with a part that is busy or unavailable says this question needed the model, which could not answer. A test asks such a question with the model stopped. Not committed yet.

**Retest:** 11/16/2026: test_assistant_page.py::test_a_question_that_needs_a_stopped_model_says_so_and_never_claims_the_rules_answered_it passes; and the full Chrome runs of 11/16 and 11/18 passed 74 of 74.

![DEF-031 retested](screenshots/TC-AS-15-2.png)


<a id="def-032"></a>

## DEF-032: Prompt v1 on the 14b missed T-2 (97%, goal 98%) and T-3 (86.1%, goal 95%) on the whole pipeline

**Found:** 11/23/2026 by Claude, the first 14b run of PD-4.7 (prompt v1) · **Case:** TC-AI-06 · **Browser:** Not a browser case (made-up documents run through the real code and model) · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. uv run python evals/pipeline.py  (2026-11-23, 12:57 to 16:36, prompt v1)
2. Read evals/reports/2026-11-23-pipeline-qwen2.5-14b-instruct-prompt-v1.md (renamed so the v2 run keeps it).

**Expected:** T-1 100% with no wrong PO; T-2 at least 98%; T-3 at least 95%; T-4 0.

**Actual:** T-1 100% (0 wrong), T-4 0, no wrong-PO match, all 53 bodies No order facts, nothing failed, T-5 1 of 48. But T-2 97% and T-3 86.1% (217 of 252 lines). The 35 lines: invoice lines written Line 2: read with no PO line (22); the vendor's numbering 10, 20, 30 copied as PO lines (8); a shipment's ETA copied onto its lines (4); one line left out (1). T-2: three Thanks, received replies called acknowledgements. Also 15 unit_differs flags that should not show (each, a price or a description in unit) and part numbers with their description, so four invoices' lines did not match the PO (line_unassigned; inv-22's billed_over_order was missed). 49 of 100 documents took over 2 minutes (middle 118 s, slowest 205 s).

**Cause:** Gaps in prompt v1: its line_no rule read as excluding an invoice's own Line 2, it said nothing about unit, and it did not say that a shipment's ETA stays off its lines or that a reply that only thanks is other. Three scan misses are OCR (M8 read as M&, DN50 as DNS0), not the model.

**Fix:** Prompt v2 (extraction/prompts.py): general rules for each gap, none keyed to a golden document. Then the whole run again. Not committed yet.

**Retest:** 11/24/2026, prompt v2, whole pipeline (09:53 to 14:08) then text only (to 20:26): T-1 100% (0 wrong), T-2 100% (met), T-4 0, no wrong-PO match, T-5 0 of 48, stability 1 answer changed. T-3 still not met: 90.9% (229 of 252) in both runs. All 23 lines are one pattern: on the 7 documents that print no line numbers, the model numbered the lines 1, 2, 3 itself (logged as DEF-033, because on inv-19 it paired a line with the wrong PO line). Every line date and every quantity T-3 counts was right except one OCR quantity (ack-22). Speed: 63 of 100 over 2 minutes in the pipeline (middle 132.5 s, slowest 298 s); text only middle 120 s, slowest 205 s. Reports: evals/reports/2026-11-24-pipeline-qwen2.5-14b-instruct.md and 2026-11-24-qwen2.5-14b-instruct.md. Final retest 11/27/2026, prompt v3 with the line-number check (DEF-033): whole pipeline T-1 100%, T-2 100%, T-3 100% (252 of 252), T-4 0, T-5 0 of 48, no wrong PO; NFR-11 met (1.5 hours a day, none over 10 minutes). Text only: T-3 99.6%. All targets met.


<a id="def-033"></a>

## DEF-033: A line number the model made up pairs a document line with the wrong PO line

**Found:** 11/25/2026 by Claude, reading the prompt v2 results of PD-4.7 · **Case:** TC-AI-06 · **Browser:** Not a browser case (made-up documents run through the real code and model) · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. uv run python evals/pipeline.py  (2026-11-24, prompt v2)
2. Read inv-19 in evals/reports/2026-11-24-pipeline-qwen2.5-14b-instruct.md: a scanned invoice that prints no line numbers and bills two of the PO's lines (SEAL-22 on PO line 1, PIN-D6 on PO line 3).

**Expected:** The invoice's lines carry no line number (the document prints none), so each is matched by its item: SEAL-22 to PO line 1, PIN-D6 to PO line 3, and lines_not_covered is raised for line 2.

**Actual:** The model returned line numbers 1 and 2. The matcher used them, so PIN-D6 was billed against PO line 2 and the person saw price_differs and unit_differs on line 2, not the real problem. The same made-up numbering appeared on 6 other documents (ack-15, ack-22, ack-28, inv-14, ship-11, ship-14), where the PO happens to list the same items in the same order, so the pairing was right by luck.

**Cause:** Two parts. (1) The model numbers the lines 1, 2, 3 when the document prints none, although the prompt says never guess a line number. (2) extraction/matching.py match_lines trusts a stated line number before the item and never checks that the item agrees, so a wrong number is enough to pair the wrong line. The scoring has no measure of line pairing, so only T-3's line_no showed it.

**Fix:** Approved by the owner 2026-11-25 (DEC-80) and built the same day: (1) extraction/matching.py: a stated number whose item is on other PO lines and not that one is never paired; the line gets line_unassigned with the field line_no, Review says the number and the part number point at different PO lines, and Accept refuses until a person types the line (TC-VAL-06, TC-ACC-08); (2) both score reports count lines paired with the wrong PO line, goal 0 (TC-AI-08); (3) prompt v3 clears numbering the document does not print. The v3 check on 18 documents (11/25) still showed made-up numbers on 6 of the 9 that print none, so (4), approved 11/26 (DEC-80 (5)): a line number counts only when the document prints one, checked in code before matching, the model's reply kept (TC-AI-09). On the stored v2 answers this gives T-3 100% and no wrong pairing. Retest: the whole run on prompt v3 with the check. Not committed yet.

**Retest:** 11/27/2026, prompt v3 with the line-number check, whole pipeline then text only: T-3 100% (252 of 252) and 99.6% (251 of 252; one OCR quantity), lines paired with the wrong PO line 0 in both, T-1 100% with none wrong, T-2 100%, T-4 0, no wrong-PO match. The 4 lines the matcher left for a person (line_unassigned) are two OCR-misread part numbers (ack-22, ack-24) and two tariff charges read as goods lines (inv-15, inv-25), as designed.


<a id="def-034"></a>

## DEF-034: TC-AS-20 counted the answers on the page, though the same sign-in had asked TC-AS-15's questions just before

**Found:** 11/26/2026 by Claude, the first full Chrome run with TC-AS-20 (PD-9.15) · **Case:** TC-AS-20 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. uv run --with playwright==1.64.1 --with axe-playwright-python==0.1.8 python scripts/browser_evidence.py
2. TC-AS-15 asks its questions as the admin; TC-AS-20 then asks six chat messages as the same admin and reloads the Assistant page.

**Expected:** After Reload the six answers are still there, newest first, and nothing is asked again.

**Actual:** The check failed: Reload lost the answers or asked again. The screenshot after Reload shows the answers still there (start over, then Thanks! Why is PO-9002 flagged?).

**Seen:** screenshots/DEF-034-before.png

![DEF-034 as found](screenshots/DEF-034-before.png)

**Cause:** The check, not the app: it expected exactly 6 answers on the page, but the page keeps a sign-in's last 10 answers and TC-AS-15's were still there. The helper that waited for each answer by its position had the same flaw.

**Fix:** scripts/browser_evidence.py: each answer is awaited by its question at the top of the page, and after Reload the newest answers must be this case's questions in order, with start over once and no more than 10 answers. Not committed yet.

**Retest:** 11/26/2026: the full Chrome run passed 75 of 75 with no script errors in the pages; TC-AS-20 passed, its six answers newest first after Reload and nothing asked again.

![DEF-034 retested](screenshots/TC-AS-20.png)


<a id="def-035"></a>

## DEF-035: TC-QB-05 failed once: the page screenshot timed out after 30 seconds

**Found:** 12/01/2026 by Claude, the Chrome run for TC-FWD-03 · **Case:** TC-QB-05 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. uv run --with playwright==1.64.1 --with axe-playwright-python==0.1.8 python scripts/browser_evidence.py
2. The first run on 12/01/2026 (the Mac was also busy: load average about 11, the demo app and its Gmail scan were running).

**Expected:** TC-QB-05 passes and its screenshot is saved.

**Actual:** Fail TC-QB-05 [Page.screenshot: Timeout 30000ms exceeded.]. 75 of 76 passed; no script errors in the pages. No screenshot of the failure was taken (the screenshot itself timed out).

**Cause:** Not found in the app: the case passed on the very next run with nothing changed. The Mac was under heavy load when it failed, so the screenshot call ran out of time.

**Fix:** None needed for the app. If it fails again under no load, look at that page's rendering (fonts or a long table) before anything else. Not committed yet.

**Retest:** 12/01/2026: the full Chrome run again, with the Mac idle (load average about 3): 76 of 76 passed, including TC-QB-05, TC-FWD-03 and TC-ALERT-07, no script errors in the pages.

![DEF-035 retested](screenshots/TC-QB-05.png)


<a id="def-036"></a>

## DEF-036: The email body and the packing-list PDF of one shipment were both accepted and counted twice

**Found:** 12/01/2026 by Claude, the full-flow walk for the demo (UAT) on a restored copy of the demo data · **Case:** TC-ACC-11 · **Browser:** Google Chrome (Playwright, scratchpad script on a copy of the demo data) · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. Read the vendor's shipment mail for PO 8097: the body and the attached packing-list PDF describe one shipment and carry the same tracking number.
2. Accept the body (lines 1 to 6), then the packing-list PDF.

**Expected:** The second document is flagged as a duplicate of the first, or its Accept is refused until a person ticks that it is a different shipment, so the shipped quantities stay as the vendor sent them.

**Actual:** Both were accepted without a duplicate flag. Shipped quantities doubled (line 2: 500 shipped of 250 ordered; line 1: 288 of 250) and the PO showed Closed.

**Cause:** `duplicate` is worked out when a document is read, against documents already accepted at that moment; both were still waiting, and the PDF's item text differs (the model glues a line number onto it, such as 7402-15631), so the line comparison does not match either. The tracking number is the same on both but is only compared with accepted shipments, at read time.

**Fix:** DEC-84: when the Review page is shown and again at Accept, a shipment notice is compared with the shipments already recorded on its PO: a tracking number in common, or exactly the same PO lines and quantities, shows the check 'already recorded on this PO' and needs the tick 'I checked'; Accept without it is refused. Worked out at that moment, not when the document was read. Invoices were already refused by their number. Not committed yet.

**Retest:** 12/01/2026: TC-ACC-10 (three tests) and TC-ACC-11 in Chrome: the packing-list copy says the shipment is already recorded and Accept without the tick is refused; a second shipment with another tracking number needs no tick.

![DEF-036 retested](screenshots/TC-ACC-11.png)


<a id="def-039"></a>

## DEF-039: A vendor invoice's line quantity was read from the ordered column, not the invoiced one

**Found:** 12/02/2026 by Claude and the owner, the live client demo (main's code, real vendor mail read through Gmail with unread-only on) · **Case:** TC-AI-07 · **Browser:** Google Chrome (the owner, live demo) · **Severity:** Medium · **Status:** Open

**Steps to reproduce**

1. Read the vendor's invoice for PO 8097 dated 11/17 (the first of two partial shipments).
2. Open it on Review.

**Expected:** Line 1 shows the invoiced quantity (144): the lines then add up exactly to the printed total.

**Actual:** Line 1 showed 250 (the ordered quantity). The check 'Goods plus charges do not equal the printed total' was shown; the person changed 250 to 144 before Accept. No screenshot: a real client document (DEC-13).

**Cause:** The model's reading: the invoice prints both the ordered and the invoiced quantity, and the model took the ordered one.

**Fix:** Not fixed. Candidates for the email-only phase: a per-vendor memory of which column holds the invoiced quantity, learned from this correction; and the totals check proposing the quantity that makes the lines add up. Not committed yet.

**Retest:** Not retested yet: the defect is open.


<a id="def-040"></a>

## DEF-040: A vendor invoice's PO number was read from the vendor's own sales order number, so it went to Unmatched

**Found:** 12/02/2026 by Claude, the live client demo (main's code, real vendor mail) · **Case:** TC-AI-07 · **Browser:** Google Chrome (the owner, live demo) · **Severity:** Medium · **Status:** Open

**Steps to reproduce**

1. The client forwarded the vendor's second invoice for PO 8097 (the balance of a partial shipment).
2. Open Review > Unmatched.

**Expected:** The invoice is matched to PO 8097, which it prints, or at least by its lines and the vendor's order number already tied to that PO.

**Actual:** The PO number was read as the vendor's sales order number; the invoice went to Unmatched and the person attached it to 8097 by hand. No screenshot: a real client document (DEC-13).

**Cause:** The model's reading: two order numbers on the page, and it took the vendor's. The vendor's order number was already known from the first shipment, but a misread PO number is not matched through it.

**Fix:** Not fixed. Candidates: when the read PO number is not a known PO but equals a vendor order number already tied to one, propose that PO; a per-vendor memory of which number is theirs. Not committed yet.

**Retest:** Not retested yet: the defect is open.


<a id="def-041"></a>

## DEF-041: A packing list's shipped quantity was read as 1, with the line number glued onto the part number

**Found:** 12/02/2026 by Claude, the live client demo (main's code, real vendor mail) · **Case:** TC-AI-07 · **Browser:** Google Chrome (the owner, live demo) · **Severity:** Low · **Status:** Open

**Steps to reproduce**

1. The client forwarded the vendor's second shipment notice for PO 8097 (106 units of line 1) with its packing-list PDF.
2. Open the packing list on Review.

**Expected:** Line 1, 106 units, part number as printed without the line number.

**Actual:** Quantity 1 and the part number with a digit glued on. The email body of the same shipment was read right; the person rejected the PDF. No screenshot: a real client document (DEC-13).

**Cause:** The model's reading of the packing-list table (the same gluing as DEF-036's note); the quantity was probably read from another column.

**Fix:** Not fixed. DEC-87 on the branch fewer-touches files a second copy of a shipment in the same email once the first is accepted, which would have filed this one. Not committed yet.

**Retest:** Not retested yet: the defect is open.


<a id="def-042"></a>

## DEF-042: The company's own PO PDF, in a forwarded copy, was read as an invoice

**Found:** 12/02/2026 by Claude, the live client demo (main's code, real mail) · **Case:** TC-AI-07 · **Browser:** Google Chrome (the owner, live demo) · **Severity:** Medium · **Status:** Open

**Steps to reproduce**

1. A forwarded copy of two of the company's own purchase orders was read.
2. Open Review > Unmatched.

**Expected:** Read as a purchase order (the company's own), so a forwarded PO copy can later create the PO and its vendor.

**Actual:** Read as an invoice with a number that is not a PO, so it went to Unmatched. No screenshot: a real client document (DEC-13).

**Cause:** The model's reading of the document type; the company's own PO layout has not been scored yet.

**Fix:** Not fixed. Part of the email-only phase: the company's own PO template is fixed, so it can be scored first and, if needed, read by a fixed reader. Not committed yet.

**Retest:** Not retested yet: the defect is open.


<a id="def-037"></a>

## DEF-037: The Assistant said PO 8100 is not in the records when asked 'Why is PO 8100 flagged?'

**Found:** 12/02/2026 by Claude, the live-demo rehearsal on a copy of the demo data · **Case:** TC-AS-21 · **Browser:** Google Chrome (Playwright, on a copy of the demo data) · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Load POs numbered 8097, 8099 and 8100 (the client numbers its POs without PO).
2. On the Assistant page ask: Why is PO 8100 flagged?

**Expected:** The answer for PO 8100: its lines, that it has no acknowledgement, and the follow-up.

**Actual:** Insufficient information in the current data: PO 8100 is not in the records. No screenshot kept: it shows the client's data (DEC-13); reproduced with made-up data in the test named.

**Cause:** The question's rules take 'PO 8100' as the number, with the word PO, as the made-up POs (PO-1005) are written. The lookup compared that whole text with the stored 8100.

**Fix:** The lookup tries the number as written first, then the same leading-PO rule as the email matcher (norm_id): PO 8100, po#8100 and P.O. 8100 find 8100; a hyphen stays part of a number, so PO-8100 does not. Branch fewer-touches. Not committed yet.

**Retest:** 12/02/2026: TC-AS-21 tests pass; by hand on a copy of the demo data with the change, Why is PO 8100 flagged? answers with PO 8100's two lines and its follow-up, and the draft for PO 8100 is for 8100.


<a id="def-038"></a>

## DEF-038: The Assistant showed the raw text @missing_po_number as its answer to 'Why is 8100 flagged?'

**Found:** 12/02/2026 by Claude, the live-demo rehearsal on a copy of the demo data · **Case:** TC-AS-21 · **Browser:** Google Chrome (Playwright, on a copy of the demo data) · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Load a PO numbered 8100.
2. On the Assistant page ask: Why is 8100 flagged? (no word PO)

**Expected:** A plain question back, or the answer.

**Actual:** The answer was '@missing_po_number'. No screenshot kept: client data (DEC-13); reproduced in the test named.

**Cause:** With no PO word the rules find no record, so the model classifies the question; it asked for clarification with a placeholder, and the app showed the model's text as it came.

**Fix:** A question back from the model is shown only when it reads as words (letters and ordinary punctuation, at least three words, no underscore or @); otherwise the fixed 'Could you say that another way?' is asked. Branch fewer-touches. Not committed yet.

**Retest:** 12/02/2026: TC-AS-21 tests pass; by hand on a copy of the demo data with the change, Why is 8100 flagged? answers 'Could you say that another way?'.


<a id="def-043"></a>

## DEF-043: A vendor's 'Sales Order 4570001' was taken as our PO 4570001 when the digits equal another PO of the same vendor

**Found:** 12/03/2026 by Claude, the pre-merge review of branch fewer-touches (ChatGPT review 2 had flagged the risk) · **Case:** TC-MATCH-08 · **Browser:** None: found by reading the code and a test with made-up data · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Two POs of one vendor exist (4569586, 4570001).
2. A document that prints no PO number arrives in an email whose subject says 'Sales Order 4570001 confirmed'.

**Expected:** No PO taken from the thread: the sales order number is the vendor's own.

**Actual:** PO 4570001 was proposed, with the note that the number came from the email.

**Cause:** DEC-86's label list includes the bare word Order, which also matches inside 'Sales Order'.

**Fix:** A label preceded by sales, vendor, supplier, work or service is ignored (matcher.po_from_thread). A person still accepts every document. Not committed yet.

**Retest:** 12/03/2026: TC-MATCH-08 tests pass on made-up data; no screenshot, nothing to see in a browser.


<a id="def-044"></a>

## DEF-044: A second part of a shipment under the same tracking number would be filed as a copy and lost

**Found:** 12/03/2026 by Claude, the pre-merge review of branch fewer-touches (ChatGPT review 2 had flagged the risk) · **Case:** TC-ACC-14 · **Browser:** None: found by reading the code and a test with made-up data · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. One email holds two shipment notices for one PO and one tracking number: 60 of line 1, and 40 of line 1 (or line 2).
2. Accept the first.

**Expected:** The second stays waiting for a person: it states other quantities.

**Actual:** It was filed as rejected, 'Same shipment as ...'.

**Cause:** DEC-87 compared only the tracking number.

**Fix:** Lines and quantities must also agree (DEC-102 (3)), and a notice with no lines is left for a person (accept.py). Not committed yet.

**Retest:** 12/03/2026: TC-ACC-14 tests pass on made-up data; TC-ACC-12 (a true copy is still filed) passes.


<a id="def-045"></a>

## DEF-045: A reader taken over by a hostile file could reach system services, so it could ask Launch Services to open a web address in a browser and get around the network block

**Found:** 12/03/2026 by Claude, the security review of the document reader (GL-3, on Opus) · **Case:** TC-MAIL-29 · **Browser:** None: found by a probe run through the real macOS sandbox and by reading the code · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. Run a script through the reader's sandbox rules that looks up com.apple.coreservices.launchservicesd, Apple Events and the pasteboard.

**Expected:** Refused: the reader needs no system service.

**Actual:** All three were reachable.

**Cause:** The rules start from 'allow everything' and denied only network, writes and other programs; system services (mach-lookup) and Apple Events stayed allowed.

**Fix:** The rules now deny mach-lookup and appleevent-send. The reader no longer works out the home folder when it starts (that asked a system service), so nothing it needs is lost. Not committed yet.

**Retest:** 12/03/2026: the probe shows all three refused; TC-MAIL-29 passes; every reader test (165) passes with Tesseract inside the sandbox.


<a id="def-046"></a>

## DEF-046: A reader taken over by a hostile file could read the database beside the originals and any file in the home folder, and hand it back as the document's text

**Found:** 12/03/2026 by Claude, the security review of the document reader (GL-3, on Opus) · **Case:** TC-MAIL-29 · **Browser:** None: found by a probe run through the real macOS sandbox and by reading the code · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. Hide only the originals folder, as the app did.
2. From inside the sandbox read the data folder's po-dashboard.db and a file elsewhere in the home folder.

**Expected:** Both refused.

**Actual:** Both were read.

**Cause:** Only the originals folder and the Keychain files were hidden; everything else the user can read was readable.

**Fix:** The whole data folder is hidden (database, backups, logs, originals), and nothing in the home folder can be read or listed except the Python the reader runs on and the app's own code folder. Not committed yet.

**Retest:** 12/03/2026: the probe shows both refused; TC-MAIL-29 passes.


<a id="def-047"></a>

## DEF-047: The app read a reader's whole answer into memory before checking its size

**Found:** 12/03/2026 by Claude, the security review of the document reader (GL-3, on Opus) · **Case:** TC-MAIL-29 · **Browser:** None: found by a probe run through the real macOS sandbox and by reading the code · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Make a reader print without end.

**Expected:** The reader is stopped once its answer passes the limit.

**Actual:** The app kept reading until the 10-minute limit, holding everything in memory.

**Cause:** subprocess.communicate collects the whole output; the size check came after it.

**Fix:** The answer is read as it comes and the reader is stopped once it passes the limit (worker._run). Not committed yet.

**Retest:** 12/03/2026: an endless answer is cut off in under 15 seconds; TC-MAIL-29 passes.


<a id="def-048"></a>

## DEF-048: A program a reader started was left running when the reader ended normally

**Found:** 12/03/2026 by Claude, the security review of the document reader (GL-3, on Opus) · **Case:** TC-MAIL-29 · **Browser:** None: found by a probe run through the real macOS sandbox and by reading the code · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. A reader starts a helper program and then answers properly.

**Expected:** The helper is stopped with the reader.

**Actual:** It was stopped only when the reader ran out of time.

**Cause:** The process group was stopped only on a time-out.

**Fix:** The reader's process group is stopped after every document. Not committed yet.

**Retest:** 12/03/2026: TC-MAIL-29 passes.


<a id="def-049"></a>

## DEF-049: A sandbox that is there but does not work would have marked every document failed instead of leaving it waiting

**Found:** 12/03/2026 by Claude, the security review of the document reader (GL-3, on Opus) · **Case:** TC-MAIL-29 · **Browser:** None: found by a probe run through the real macOS sandbox and by reading the code · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. sandbox-exec exists but refuses to apply its rules (for example inside another sandbox).

**Expected:** Nothing is read and documents wait, with the banner saying so.

**Actual:** Each reading would stop with an error and the document would be marked failed.

**Cause:** Fail-closed checked only that the file /usr/bin/sandbox-exec exists.

**Fix:** A probe is run through the same rules first and must show each fence holding (network, writes, hidden folder, home folder, system services); a failure is tried again after five minutes. Not committed yet.

**Retest:** 12/03/2026: TC-MAIL-29 passes; the probe passes on this Mac.


<a id="def-050"></a>

## DEF-050: With the reader container unreachable, checking the reader hung for ever

**Found:** 12/03/2026 by Claude, running the reader container in Docker (GL-4, on Opus) · **Case:** TC-OPS-14 · **Browser:** None: found by reading as another user in the app container, which hung · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. Point the app at a reader socket it cannot open.
2. Ask it to read a document.

**Expected:** The document waits, with the banner saying the reader is not available.

**Actual:** The call never returned: the scanner and the health banner would have stopped with it.

**Cause:** The probe ran while holding the fence lock, and its error path cleared the fence, taking the same lock again (it is not re-entrant).

**Fix:** Only a failed reading clears the fence, outside the lock; the probe's own failure just answers no. Not committed yet.

**Retest:** 12/03/2026: TC-OPS-14 passes; test_a_reader_that_cannot_be_reached_leaves_the_document_waiting_without_hanging.


<a id="def-051"></a>

## DEF-051: The reader container could not stop a reading at its time limit

**Found:** 12/03/2026 by Claude, running the reader container in Docker (GL-4, on Opus) · **Case:** TC-OPS-14 · **Browser:** None: found by a slow scan with a 2-second limit; the reader's log said PermissionError · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. Read a large noisy scan with a 2-second limit through the reader container.

**Expected:** The reading is stopped at the limit with everything it started, and the document is marked too slow to read.

**Actual:** The stop was refused (PermissionError) and the request dropped; the scan ran on until it ended by itself.

**Cause:** The supervisor is root with only the setuid and setgid capabilities, so it may not signal a process of another user.

**Fix:** A stop starts a small process as the worker user that signals every process of that user. No capability is added, and it also reaches a child that left its process group. Not committed yet.

**Retest:** 12/03/2026: TC-OPS-14 passes; the reading stops at about 2 seconds and says it took too long.


<a id="def-052"></a>

## DEF-052: Every stopped scan left a zombie Tesseract in the reader container

**Found:** 12/03/2026 by Claude, running the reader container in Docker (GL-4, on Opus) · **Case:** TC-OPS-14 · **Browser:** None: found by listing the reader container's processes after a stopped reading · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Stop a scan at its time limit.
2. List the reader container's processes.

**Expected:** Nothing of the reading is left.

**Actual:** A zombie Tesseract of the worker user stayed; enough of them would use up the container's 64 processes and stop all reading.

**Cause:** The supervisor was process 1, and nothing reaped orphaned grandchildren.

**Fix:** The reader runs with an init in front (init: true), and the supervisor refuses to serve as process 1. Not committed yet.

**Retest:** 12/03/2026: TC-OPS-14 passes; three stopped scans leave nothing behind, and a reader with no init serves nothing.


<a id="def-053"></a>

## DEF-053: The release workflow was not valid YAML, so GitHub marked it failed on every push and no tag could ever have been released

**Found:** 12/05/2026 by Claude, running zizmor over the workflows (housekeeping, on Opus) · **Case:** TC-SEC-07 · **Browser:** None: found by parsing .github/workflows/release.yml · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Push to main.
2. Look at the Actions tab, or parse release.yml.

**Expected:** release.yml loads, runs only on a version tag, and does nothing on an ordinary push.

**Actual:** 'mapping values are not allowed in this context' at line 26: a one-line run: command held ': ' inside 'Not on main: no release.'. GitHub showed a failed release.yml run on every push from 12/04 on, beside the green CI; Claude reported only the CI workflow's result and did not notice.

**Cause:** The step was written as a plain YAML value, and TC-OPS-17 tested the release script, not the workflow file around it.

**Fix:** The command is a block (run: |). zizmor now checks every workflow on each push and weekly (security.yml), so a workflow that does not parse fails at once. Not committed yet.

**Retest:** 12/05/2026: release.yml parses (PyYAML and zizmor); zizmor reports no findings.


<a id="def-054"></a>

## DEF-054: With restic taken from its own release, the nightly backup could not find it

**Found:** 12/05/2026 by Claude, running scripts/container_check.sh after moving restic to its own release (on Opus) · **Case:** TC-OPS-15 · **Browser:** None: found by the container checks · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. Build the image with restic copied to /usr/local/bin.
2. Run scripts/container_check.sh.

**Expected:** The first night's backup works.

**Actual:** 'the first night works (restic is not installed)': the backup failed.

**Cause:** The backup code runs restic with PATH=/usr/bin:/bin only, on purpose, so that nothing planted elsewhere is run; the new binary was in /usr/local/bin.

**Fix:** The image puts restic at /usr/bin/restic, with a comment saying why. Found before the change was committed. Not committed yet.

**Retest:** 12/05/2026: scripts/container_check.sh passes, every backup check included; the pilot dry run passes.


<a id="def-055"></a>

## DEF-055: restic 0.20 stops when it cannot make its cache, so the dry run's direct restic calls failed, and the wrong-password check would have passed for the wrong reason

**Found:** 12/05/2026 by Claude, running scripts/pilot_dry_run.sh after moving restic to 0.20.0 (on Opus) · **Case:** TC-OPS-19 · **Browser:** None: found by the pilot dry run · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Run scripts/pilot_dry_run.sh with restic 0.20.0 in the image.

**Expected:** E1 counts one snapshot; E3 fails to open the backup because the password is wrong.

**Actual:** E1's count could not be read (restic: 'mkdir /home/app: read-only file system'), and E3 would have 'passed' on that same error.

**Cause:** restic 0.14 only warned when it had no cache; 0.20 stops. The app's own calls give restic a cache folder and were not affected; the dry run's direct calls did not, and E3 checked only that restic failed, not why.

**Fix:** The dry run's direct calls use --no-cache, and E3 checks that restic says 'wrong password'. OPERATIONS 17 E1 says restic --no-cache snapshots. Not committed yet.

**Retest:** 12/05/2026: the pilot dry run passes, E3 with 'restic: wrong password'.


<a id="def-056"></a>

## DEF-056: Five PO-page cases read the Shipments and tracking table instead of the lines table

**Found:** 12/11/2026 by Claude, browser evidence run in Chrome (PD-1.14.4, on Opus) · **Case:** TC-EVT-04 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Run scripts/browser_evidence.py after the Shipments and tracking panel was added (PR #19).

**Expected:** TC-EVT-04, 05, 06, 08 and 09 check the PO's lines.

**Actual:** They failed: 'the short-confirmed line did not stay open with 4.5', 'the line is not Closed', and so on. The page itself was right.

**Seen:** screenshots/DEF-056-before.png

![DEF-056 as found](screenshots/DEF-056-before.png)

**Cause:** The cases read 'the first table on the page'. A PO with a shipment now shows its tracking table first, above the lines.

**Fix:** The cases find the lines table by its Ordered column (LINES in scripts/browser_evidence.py). No change to the app. Commit (this branch).

**Retest:** 12/11/2026, Claude in Chrome: pass (TC-EVT-04, 05, 06, 08, 09); the full run passed 80 of 80.

![DEF-056 retested](screenshots/TC-EVT-04.png)


<a id="def-057"></a>

## DEF-057: The made-up QuickBooks report closed the sample POs that later cases still use

**Found:** 12/11/2026 by Claude, browser evidence run in Chrome (PD-1.14.4, on Opus) · **Case:** TC-PIMP-06 · **Browser:** Google Chrome 159.0.8154.58 (scripts/browser_evidence.py) · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Run scripts/browser_evidence.py: TC-PIMP-01 imports purchase_orders_sample.csv (POs dated 11/02 and 11/03), then TC-PIMP-06 hands quickbooks_open_pos_110526.csv (exported 11/05) to the QuickBooks page.

**Expected:** The hand-over previews the report; PO-2001 and PO-2002 stay open for TC-EVT-09 and TC-HOME-01.

**Actual:** The upload closed PO-2001 and PO-2002 ('Closed 3 lines on 2 purchase orders'), as DEC-104 says it should; TC-PIMP-06, TC-EVT-09 and TC-HOME-01 then failed.

**Seen:** screenshots/DEF-057-before.png

![DEF-057 as found](screenshots/DEF-057-before.png)

**Cause:** The test data predates DEC-104: two POs in the sample file were dated before the report and missing from it, which now means finished. The app behaved as decided.

**Fix:** The sample POs are dated 11/06 and 11/07, after the report's export date, so the date rule keeps them open. The close itself is tested on purpose by TC-QB-17. No change to the app. Commit (this branch).

**Retest:** 12/11/2026, Claude in Chrome: pass (TC-PIMP-06, TC-EVT-09, TC-HOME-01); the full run passed 80 of 80.

![DEF-057 retested](screenshots/TC-PIMP-06.png)


<a id="def-058"></a>

## DEF-058: A line whose item name differs from QuickBooks' is closed while QuickBooks still lists it as open

**Found:** 12/11/2026 by Claude, security review before the first tag (on Opus), reading ledger/quickbooks.py close_missing · **Case:** TC-QB-13 · **Browser:** None: found by reading the code · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. A PO in the app has line 1 'Bolts:M8' and line 2 'M8 nut' (the name as the PO email gave it).
2. Upload an Open POs report that lists the PO with both of its lines open, as 'Bolts:M8' and 'Nuts:M8'.

**Expected:** Both lines stay open: the PO is on the report and nothing about it is finished. If a name cannot be matched, the PO is left open and named, as DEC-104 does when no name matches.

**Actual:** Line 2 is closed, marked 'Closed - as per QuickBooks Report', because 'm8 nut' is not among the report's names for the PO; it drops out of follow-up alerts. (Found by reading the code at ledger/quickbooks.py:430; no failing run yet.)

**Cause:** When a PO is on the report, each of its lines is closed unless its own name matches one of the report's names. DEC-104 covered a PO where no name matches, not one where only some do. item_key also keeps only the part after the last ':', so 'Bolts:M8' and 'Nuts:M8' both become 'm8'.

**Fix:** A listed PO's lines are closed by name only when every item the report lists for it matches a line in the app; otherwise nothing on it is closed and it is named under 'Left open'. Full names are compared first (case and spacing ignored), and the name without QuickBooks' parent only when it is unambiguous. The old comparison also failed the other way: 'Bolts:M8', 'Nuts:M8' and 'Washers:M8' were all 'm8', so a Washers line QuickBooks had finished was never closed. DEC-104 (6) and ARCHITECTURE 4 updated. 3 new tests, each failing on the old code. Commit (this branch).

**Retest:** 12/11/2026, Claude: test_quickbooks.py passes, including the 3 new tests; they fail on the code before the fix.


<a id="def-059"></a>

## DEF-059: The huge-sheet test failed once on Linux because refusing the file took longer than its 5 seconds

**Found:** 15/12/2026 by GitHub Actions, the linux job on main (run 49577014369); logged by Claude on 18/12/2026 · **Case:** TC-SEC-03 · **Browser:** None: an automated test · **Severity:** Low · **Status:** Open

**Steps to reproduce**

1. Run the whole suite on Linux with documents read through the reader container (TC-OPS-16).
2. test_sheets.py::test_a_sheet_that_claims_to_be_huge_is_cut_off_quickly.

**Expected:** The workbook is refused with 'More than 5000 rows' in under 5 seconds.

**Actual:** It was refused, but after about 7.7 seconds, so the time assertion failed.

**Cause:** Not established. The same job passed on the next commit, which points to a slow shared runner.

**Fix:** None yet. Not committed yet.

**Retest:** Not yet: it passed in later runs, which does not show the cause.


<a id="def-060"></a>

## DEF-060: A reader test failed once on macOS: the app said the reader container had not passed its self-check

**Found:** 19/12/2026 by GitHub Actions, the macOS job on PR #31 (run 50428177303); logged by Claude · **Case:** TC-OPS-14 · **Browser:** None: an automated test · **Severity:** Low · **Status:** Open

**Steps to reproduce**

1. Run the whole suite on macOS.
2. test_reader_service.py::test_the_app_reads_through_the_reader_once_it_has_passed_its_probe.

**Expected:** The app's probe of the stand-in reader passes and the document's text comes back.

**Actual:** ReaderUnavailable: 'the reader container is missing or did not pass its self-check'. 2,185 tests passed, this one failed.

**Cause:** Not established. The PR changed no reader code, the same commit passed on Linux, the rerun passed, and 40 local runs of the file passed. The test waits at most 10 seconds for the stand-in's socket and does not fail if it never answers, which is one thing to look at.

**Fix:** None yet. Not committed yet.

**Retest:** Not yet: the rerun passed, which does not show the cause.


<a id="def-061"></a>

## DEF-061: An admin's account actions are recorded with no address in the audit trail

**Found:** 19/12/2026 by Claude, building the browser cases for PT-B.2.6 · **Case:** TC-SIGN-12 · **Browser:** Google Chrome, screenshots/TC-SIGN-12-3.png (the audit trail) · **Severity:** Low · **Status:** Open

**Steps to reproduce**

1. Signed in as an admin, add a person on People.
2. Read the Audit trail.

**Expected:** Like a sign-in, the row says where the action came from.

**Actual:** The 'From' column is empty on 'user_created'. By reading the code, the same holds for password reset, unlock, disable, enable, unlink and role change. It is the same in every profile and older than the cloud work.

**Cause:** auth/service.py records these without a client address, and pages/admin.py does not pass one to them.

**Fix:** None yet: the owner decides. Not committed yet.

**Retest:** Not yet.


<a id="def-062"></a>

## DEF-062: 'Add a person' offers the admin role first

**Found:** 19/12/2026 by Claude, building the browser cases for PT-B.2.6 · **Case:** TC-SIGN-12 · **Browser:** Google Chrome, screenshots/TC-SIGN-12-3.png (the audit trail) · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Signed in as an admin, open People, type an email and press Add without touching Role.

**Expected:** The person gets the role with the least rights, buyer.

**Actual:** The person is added as an admin.

**Cause:** ROLES is ('admin', 'buyer') and the form's list selects its first entry. It is the same in every profile.

**Fix:** The list of roles starts with the one with the fewest rights, buyer, so both the form and any later list offer it first. The browser cases TC-SIGN-04 and TC-SIGN-12 now add a person without touching the role. Commit 33c4b23.

**Retest:** 19/12/2026, Claude: the new test fails on the old code and passes on the fix; TC-SIGN-04 and TC-SIGN-12 pass in Chrome.

![DEF-062 retested](screenshots/TC-SIGN-04.png)


<a id="def-063"></a>

## DEF-063: With Microsoft unreachable after a restart, presses of 'Sign in' stop the whole app, the emergency page included

**Found:** 19/12/2026 by Claude, security review of the cloud sign-in (on Opus) · **Case:** TC-SIGN-14 · **Browser:** None: found by reading the code and by a script · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. Production profile, the app just started, Microsoft not answering.
2. 60 people press 'Sign in with Microsoft'.
3. Open /health, or the emergency page.

**Expected:** The sign-in says Microsoft could not be reached. Every other page answers as usual, above all the emergency page, which exists for this day.

**Actual:** No page answered within 40 seconds. With a 1-second wait standing for the real 10, the emergency page took 20.6 seconds.

**Cause:** auth/microsoft.py reads Microsoft's addresses when it is first used, with up to 10 seconds' wait and inside a lock. A failure is not remembered, so every press queues behind the lock and tries again, and together they hold all 40 of the app's worker threads. Once one call has worked after a start, this cannot happen until the next start.

**Fix:** One visitor waits for Microsoft's addresses and the others are told at once to try again. After a failure everyone is told so at once for 15 seconds. Commit de10534.

**Retest:** 19/12/2026, Claude: the same script, 60 presses with Microsoft silent: /health and the sign-in page answered in 0.0 seconds and one call went to Microsoft. Two new tests fail when either half of the fix is undone.


<a id="def-064"></a>

## DEF-064: On the cloud server, Caddy could read every secret in the Key Vault if it were taken over

**Found:** 19/12/2026 by Claude, security review of the cloud sign-in (on Opus) · **Case:** TC-OPS-24 · **Browser:** None: found by reading the code and by a script · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Read deploy/azure/cloud-init.yaml, main.bicep and compose.production.yaml. Not run on Azure.

**Expected:** The program that faces the internet can reach no secret of the app.

**Actual:** Caddy is on the host's network and nothing stops it asking Azure's metadata service (169.254.169.254) for the server's identity, which may read every secret in the vault. Its own user and folder (ARCHITECTURE 19.4) do not help against that.

**Cause:** ARCHITECTURE 19.4 accepts that any process can reach the metadata service, because the app already holds the secrets. That was written before Caddy, which holds none, was added.

**Fix:** The server's own firewall rules let only root reach the metadata service and the Azure agent's address. They are loaded before the secrets are fetched, and Docker does not start without them. Commit de10534.

**Retest:** 19/12/2026, Claude: scripts/fence_check.sh (TC-OPS-26) on Ubuntu 24.04 in Docker: Caddy's user, the app's user and nobody are refused, root is not. Undoing either rule fails it. Not run on Azure (PT-B.4).


<a id="def-065"></a>

## DEF-065: An unexpected error writes its own text, and database values, to the container's log

**Found:** 19/12/2026 by Claude, security review of the cloud sign-in (on Opus) · **Case:** TC-OPS-04 · **Browser:** None: found by reading the code and by a script · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Make a page fail with an unexpected error whose message holds made-up document text, and a database statement with a made-up value.
2. Read what the app writes to standard error, which Docker keeps and the support user's 'logs' shows.

**Expected:** Ids and counts only, never document text (OPERATIONS 18). The app's own log keeps to this.

**Actual:** The made-up text and the database value are both in standard error, in the full error report. The pilot has this too.

**Cause:** auth/gate.py records only the kind of error but passes the error on, and the web server (uvicorn) prints it in full. The database engine is not told to hide its values.

**Fix:** What the web server prints now goes through a formatter that gives the kind of error and where it happened, never its words, and both database engines hide their values. It covers the pilot too. Commit de10534.

**Retest:** 19/12/2026, Claude: the same script through the app's own start: neither the made-up text nor the database value is in standard error; the kind of error and the place are. The new tests fail when each part of the fix is undone.


<a id="def-066"></a>

## DEF-066: A stranger can keep people from signing in with Microsoft

**Found:** 19/12/2026 by Claude, security review of the cloud sign-in (on Opus) · **Case:** TC-SIGN-12 · **Browser:** None: found by reading the code and by a script · **Severity:** Low · **Status:** Fixed and retested

**Steps to reproduce**

1. Production profile. Eight strangers send made-up codes to the return address without stopping, while a person signs in 20 times.

**Expected:** The person signs in.

**Actual:** 19 of the 20 sign-ins were refused with 'Too many sign-ins at once'. People already signed in were not affected.

**Cause:** The four places for exchanging a code with Microsoft are shared by everyone. Nothing limits how many one address may take.

**Fix:** Eight places in all and at most two for one address. Left over: people who share the stranger's address, and a stranger with four addresses or more (ARCHITECTURE 19.3). Commit de10534.

**Retest:** 19/12/2026, Claude: the same script, strangers at one address and the person at another: 20 of 20 sign-ins worked, the slowest in 0.4 seconds. From the strangers' own address all 20 were refused, as written down. The new test fails when either limit is undone.


<a id="def-067"></a>

## DEF-067: A release built on a Mac with an old Docker cache ships Debian packages older than the ones CI scanned

**Found:** 21/12/2026 by Claude, building PT-B.3.1 (the strict image scan) · **Case:** TC-OPS-17 · **Browser:** None: found by a script · **Severity:** Medium · **Status:** Fixed, not yet retested on a real release

**Steps to reproduce**

1. Build the image once, wait until Debian publishes a security update for one of its packages (expat, 2.5.0-1+deb12u6, was the case on 21/12/2026), then build it again with the same Dockerfile, as scripts/release_image.sh does.
2. Look at the package's version in the new image, and run scripts/osv_scan.sh --image-strict.

**Expected:** Each release has every Debian security update published when it is built, as the Dockerfile's `apt-get upgrade` intends, and as CI's fresh build has when it is scanned.

**Actual:** Docker reuses the cached `apt-get upgrade` layer, so the image keeps expat 2.5.0-1+deb12u5 and the strict scan reports a published fix for it. CI's scan, on a fresh build, would pass; the release is built on the Mac and is not the image CI scanned.

**Cause:** scripts/release_image.sh runs `docker build` with the Mac's cache, and the upgrade layer changes only when a line above it in the Dockerfile changes.

**Fix:** scripts/release_image.sh builds with `--pull --no-cache` (PB.1, 28/12/2026, the owner chose to fix it before the first tag). The release workflow also builds on a fresh runner, so the pushed image is never the Mac's cache. A test (tests/test_release_gate.py) fails if either flag is dropped. Commit (this branch).

**Retest:** 28/12/2026, Claude: the new test passes, and fails when the flags are removed. A real no-cache release build is the first tag's run.


<a id="def-068"></a>

## DEF-068: The nightly backups never trim old copies: every night's copy is kept for ever, not 35

**Found:** 22/12/2026 by Claude, building PT-B.3.2 (the Azure backup proof) · **Case:** TC-OPS-15 · **Browser:** None: found by a script · **Severity:** High · **Status:** Fixed and retested

**Steps to reproduce**

1. In the real image, make three restic copies of three folders with different names, on three different days, with `--host po-dashboard --tag nightly`, as three nights do (each night's staging folder is named po-dashboard-nightly-DATE-TIME).
2. Run the app's trim, `forget --host po-dashboard --keep-daily 2 --prune`, and count the copies.

**Expected:** Two copies are left: one for each of the last two days. The app's own `--keep-daily 35` keeps 35 daily copies, as ARCHITECTURE 18.7 and TC-OPS-15 say.

**Actual:** All three are left. restic groups copies by host and by the folders backed up before it applies a rule, and each night's folder has a new name, so each night is a group of one whose newest copy is kept. The pilot's OneDrive folder, and the cloud server's storage bill, would grow every night for ever. TC-OPS-15 did not see it: its second night's count of 2 is what a working trim gives too, within 35 days.

**Cause:** src/po_dashboard/ops/offsite.py calls `restic forget` without `--group-by`, so restic's default grouping (host and paths) applies.

**Fix:** The trim groups by host alone (`--group-by host`). Each copy now carries the night's own time in UTC (`backup --time`, with TZ=UTC for restic), so the checks can make nights on different days, and a night retried later the same day replaces that day's copy. A test fails without `--group-by host`. Commit fed7089.

**Retest:** 22/12/2026, Claude: the same three copies with `--group-by host` leave two. scripts/container_check.sh passes with a new check: in the real image, a second run on a day leaves one copy for it. scripts/azure_backup_check.sh passes too.


<a id="def-069"></a>

## DEF-069: The installer refuses a valid Anthropic key typed at its hidden prompt

**Found:** 30/12/2026 by Claude, reading install.sh during the client visit, before it was run there · **Case:** TC-OPS-18 · **Browser:** None: found by a script · **Severity:** High · **Status:** Fixed, not yet retested on a real release

**Steps to reproduce**

1. Run the installer's own `ask` function with the hidden option, as install.sh does for the Anthropic key, and give it a made-up key of the right shape.

**Expected:** The key is accepted.

**Actual:** The answer starts with a new line, so the check for `sk-ant-` refuses it and the install stops.

**Cause:** deploy/install.sh prints the new line after a hidden prompt to standard output, which is where the answer is read from. TC-OPS-18 and TC-OPS-19 give the secrets with `--secrets-from`, so neither used the prompt.

**Fix:** The new line goes to standard error. On the client's PC, v0.1.0 is installed with `--secrets-from` instead. Commit 5317353.

**Retest:** 30/12/2026, Claude: the same made-up key is accepted by the changed function. The whole installer has not been run again.


<a id="def-070"></a>

## DEF-070: No mail is read from a real Microsoft 365 mailbox: the app refuses Microsoft's own link to the next read

**Found:** 30/12/2026 by The owner, on the client's PC: the first read of a real Microsoft 365 mailbox · **Case:** TC-OPS-11 · **Browser:** None: found on the pilot install · **Severity:** Critical · **Status:** Fixed and retested

**Steps to reproduce**

1. Install v0.1.0 against a real tenant; the one-mailbox check passes and the mailbox is recorded.
2. Let the app scan the mailbox.

**Expected:** The scan finishes and the position for the next scan is saved.

**Actual:** Every scan of both folders fails with 'could not read the mailbox (GraphError)'. A read-only check on the PC (30/12/2026) got status 200 for both folders, with a delta link of the form users/ADDRESS/mailFolders('inbox')/messages/delta.

**Cause:** src/po_dashboard/mail/graph.py accepted a next or delta link only if it began with exactly the address the app had asked for (users/ADDRESS-with-%40/mailFolders/inbox). Microsoft writes the same address its own way. The pretend Graph in the tests repeated the app's form, so no test could see it.

**Fix:** The link is accepted when it names the same host, mailbox and folder in any of those forms, and only its query is used, on the app's own address; any other place is still refused. The pretend Graph now writes links as Microsoft does. Commit 5317353.

**Retest:** 30/12/2026, Claude: tests/test_graph.py passes, and its new tests fail on the old code. 30/12/2026, on the client's PC with v0.1.1: the mailbox is read and the error is gone.


<a id="def-071"></a>

## DEF-071: Claude refuses every document: the form the app asks it to fill in is not one it accepts

**Found:** 30/12/2026 by The owner, on the client's PC: the first documents sent to the real Claude · **Case:** TC-OPS-12 · **Browser:** None: found on the pilot install · **Severity:** Critical · **Status:** Fixed, waiting for the owner's retest

**Steps to reproduce**

1. Install v0.1.1 with a real Claude key.
2. Let the app read any email.

**Expected:** The document is read and waits on Review.

**Actual:** All five documents landed on Failed documents with 'the model server gave no answer, even after 4 tries'. Repeated with a made-up order on 31/12/2026, Claude's reason was: Invalid schema: Enum value 'UPS' does not match declared type '['string', 'null']'.

**Cause:** The carrier field listed its choices (UPS, FedEx ... or null) on a field declared as text or null. The local model's server accepts that; Claude's does not. The pretend Claude in the tests accepts any form, and no real call had been made before the pilot.

**Fix:** strict_schema in src/po_dashboard/models/llm.py writes such a field as two alternatives with the same meaning. The local model's form is unchanged. A test now checks every form the app sends to Claude for this shape. Commit 96be0d5.

**Retest:** 31/12/2026, Claude: the real Claude refuses the old form and reads a made-up order with the new shape. Released in v0.1.2 the same day. Still to retest on the client's PC.


<a id="def-072"></a>

## DEF-072: An accepted document still says No PO line matched when a person typed the line number

**Found:** 31/12/2026 by Claude, while making the pictures for the client's guide · **Case:** TC-ACC-09 · **Browser:** Chrome · **Severity:** Low · **Status:** Fixed and retested, released in v0.1.3

**Steps to reproduce**

1. Open a document whose item is the vendor's own code and that states no line number.
2. Type the PO line number and press Accept.
3. Open the document again.

**Expected:** The line shows the PO line it was recorded on.

**Actual:** The entry is recorded on the right PO line, but the document's page says No PO line matched. Repeated on 31/12/2026 with a temporary test and made-up data.

**Cause:** The accepted values are kept as text, so the line number is '1', and the matcher takes only a whole number (_stated in src/po_dashboard/extraction/matching.py). The page then matches on the item alone. TC-ACC-09 covers a retyped item, not a typed line number.

**Fix:** The page turns the typed line number back into a whole number before it matches. Commit 76a3bb2.

**Retest:** 31/12/2026, Claude: a test types the line number; it fails without the fix.


<a id="def-073"></a>

## DEF-073: Rollback cannot go back past a release that changed the database

**Found:** 31/12/2026 by Claude, while writing the v0.1.2 install steps · **Case:** TC-OPS-18 · **Browser:** None · **Severity:** High · **Status:** Open

**Steps to reproduce**

1. Install a release with a migration over an older one.
2. Run support.sh rollback.

**Expected:** The earlier version runs again, or the script says why it cannot.

**Actual:** The script starts the earlier image, which refuses to start: 'This database was changed by a newer version of the app (revision 0017)'. Repeated on 31/12/2026 with the code of v0.1.1 on a database upgraded by v0.1.2.

**Cause:** deploy/support.sh changes the image only. The app's safety copy from before the migration is not put back.

**Fix:** Not fixed yet. OPERATIONS 7 and 17 now warn. For a later release: rollback says so before it stops anything, and offers the safety copy. Not committed yet.

**Retest:** Not yet.


<a id="def-074"></a>

## DEF-074: After a Windows restart the app does not come back: the scheduled task never runs

**Found:** 30/12/2026 by The owner, on the client's PC: the first restart · **Case:** TC-OPS-22 · **Browser:** None · **Severity:** High · **Status:** Open: fixed by hand on the client's PC, not in the script

**Steps to reproduce**

1. Run register-keep-wsl-task.ps1 for the app's own Windows account.
2. Restart Windows, or start the task by hand.

**Expected:** The task starts Ubuntu and the page opens with nobody signed in.

**Actual:** The page did not load after 10 minutes. The task's last result is 267011 (it has never run), also when started by hand.

**Cause:** Confirmed on the client's PC: the app's standard Windows account did not have the 'Log on as a batch job' right. The script neither gives nor checks it, and the steps did not say so.

**Fix:** On the client's PC the owner added the account under 'Log on as a batch job' by hand. The script and the written steps do not do it yet. Not committed yet.

**Retest:** Reported by the owner on 31/12/2026: after the account was added, the app started by itself after a restart.


<a id="def-075"></a>

## DEF-075: The start-up task cannot write its own log

**Found:** 30/12/2026 by The owner, on the client's PC: looking for the task's log · **Case:** TC-OPS-22 · **Browser:** None · **Severity:** Medium · **Status:** Open

**Steps to reproduce**

1. Run register-keep-wsl-task.ps1 for a standard account.
2. Look for C:\ProgramData\po-dashboard\keep-wsl.log.

**Expected:** The log exists and says what the task did.

**Actual:** There is no log file. It was created and opened to the account by hand.

**Cause:** The script gives the account read-only rights on the folder in which the task writes its log.

**Fix:** Not fixed yet: the script should make the log file and let the account write to that file only. Not committed yet.

**Retest:** Not yet.


<a id="def-076"></a>

## DEF-076: With a Microsoft 365 mailbox connected, the app still talks about Gmail and Google

**Found:** 30/12/2026 by The owner, on the client's PC · **Case:** TC-OPS-11 · **Browser:** Not recorded · **Severity:** Medium · **Status:** Fixed and retested, released in v0.1.3

**Steps to reproduce**

1. Install with a Microsoft 365 mailbox.
2. As an admin, open Mailboxes, then Settings.

**Expected:** The pages speak of the kind of mailbox that is connected.

**Actual:** Mailboxes offers 'Connect your mailbox', says the sign-in is on Google's own page and that mail is stored on the office Mac, and may show a Connect Gmail button. Settings shows 'Read only unread mail: Gmail only'.

**Cause:** src/po_dashboard/pages/mailboxes.py looks only for a Gmail mailbox when it decides whether to offer Connect, so a Microsoft 365 one counts as none. The words in mailboxes.html and settings.html are fixed for Gmail and the owner's Mac.

**Fix:** With a Microsoft 365 mailbox, or an app set up for one: no Connect card and no Gmail setting, a posted Connect is refused, and the pages say PO Dashboard, not the office Mac. Commit 76a3bb2.

**Retest:** 31/12/2026, Claude: tests, and TC-MAIL-31 in Chrome.


<a id="def-077"></a>

## DEF-077: The rule that removes old versions of the backups would undo the 35-day protection

**Found:** 31/12/2026 by Claude, the security review PT-B.3.5 · **Case:** TC-OPS-28 · **Browser:** None: found by reading the code · **Severity:** High · **Status:** Fixed, waiting for the rehearsal (PT-B.4)

**Steps to reproduce**

1. Read backup.bicep's lifecycle rule beside Microsoft's page on how a version's age is counted.

**Expected:** A backup file that a stolen server deletes can be brought back for 35 days.

**Actual:** Azure counts a version's age from its first write. A file older than 35 days that is deleted today becomes a version that is already too old, and the rule removes it at its next run. It would then be only soft-deleted, outside what Microsoft says point-in-time restore uses.

**Cause:** The rule was written as if the age started when the file was replaced or deleted.

**Fix:** The rule is removed. Pruned files stay as versions; the budget alert watches the cost. Commit 407f7ff.

**Retest:** 31/12/2026, Claude: the template has no such rule, and putting one back fails the test. Bringing deleted files back on real Azure is the rehearsal's proof (PT-B.4).


<a id="def-078"></a>

## DEF-078: The missed-backup alert uses a window Azure does not list, and would email every 15 minutes

**Found:** 31/12/2026 by Claude, the security review PT-B.3.5 · **Case:** TC-OPS-28 · **Browser:** None: found by reading the code · **Severity:** Medium · **Status:** Fixed, waiting for the rehearsal (PT-B.4)

**Steps to reproduce**

1. Compare the alert's windowSize with the values the Terraform provider for Azure documents.

**Expected:** Azure accepts the template, and a missed backup sends one email a day.

**Actual:** The window is 36 hours; the listed values go from 24 to 48. The rule does not close itself and had no pause, so it could notify at every 15-minute check.

**Cause:** Bicep checks only that the window is text, and nothing has been deployed yet.

**Fix:** The window is 48 hours and the query looks back 36; actions pause for a day after each email. That Azure accepts it is the rehearsal's proof. Commit 407f7ff.

**Retest:** 31/12/2026, Claude: the template compiles and lints clean, and the old window fails the test. That Azure accepts it and emails once a day is the rehearsal's proof (PT-B.4).


<a id="def-079"></a>

## DEF-079: A stolen server that deletes the backups and keeps writing raises no alert

**Found:** 31/12/2026 by Claude, the security review PT-B.3.5 · **Case:** TC-OPS-28 · **Browser:** None: found by reading the code · **Severity:** High · **Status:** Fixed, waiting for the rehearsal (PT-B.4)

**Steps to reproduce**

1. Follow what is logged when a blob or the container is deleted straight at the storage, with the server's own identity.

**Expected:** Both people are told in time to bring the copies back.

**Actual:** Only writes were logged, so deletes left no trace, and the missed-backup alert stays quiet while anything is written. Changes to the alerts' own email list, a new role on the Key Vault, Run Command and disk copies were not reported either.

**Cause:** The alerts were designed for a backup that stops, not for one that is destroyed.

**Fix:** Deletes are logged and have their own alert; both change alerts watch the operations that were missing. Commit 407f7ff.

**Retest:** 31/12/2026, Claude: undoing the log, the alert or a watched operation each fails a test. That the emails arrive is the rehearsal's proof (PT-B.4).


<a id="def-080"></a>

## DEF-080: A restore from the nightly copies unpacks into memory

**Found:** 31/12/2026 by Claude, the security review PT-B.3.5 · **Case:** TC-OPS-27 · **Browser:** None: found by reading the code · **Severity:** Medium · **Status:** Fixed and retested

**Steps to reproduce**

1. Read restore_from_restic beside compose.yaml, where /tmp is a tmpfs.

**Expected:** A restore of any size that fits on the data disk works.

**Actual:** The copy is unpacked in /tmp, which is the container's memory: a few gigabytes of originals would fill it and the restore would fail on the day it is needed. The pilot is the same (v0.1.2 and before).

**Cause:** The scratch folder was left at Python's default place.

**Fix:** The copy is unpacked in the target folder, on the data disk, and removed at the end. In the next version; v0.1.2 is unchanged. Commit 407f7ff.

**Retest:** 31/12/2026, Claude: the test fails on the old code. scripts/azure_backup_check.sh restores in the real container with the new code. A copy larger than memory was not tried.


<a id="def-081"></a>

## DEF-081: The runbook's steps after a break-in would lock the app out of its own backups

**Found:** 31/12/2026 by Claude, the security review PT-B.3.5 · **Case:** TC-OPS-29 · **Browser:** None: found by reading the code · **Severity:** High · **Status:** Fixed, waiting for the rehearsal (PT-B.4)

**Steps to reproduce**

1. Follow OPERATIONS section 20 A and D for a stolen server.

**Expected:** The steps stop the thief and keep the copies readable.

**Actual:** They said to change the Key Vault's secrets, which includes the backup password: with a new one no copy can be read and every night fails. They also did not take away the server's right to the backups, and a sign-in already given outlives a stopped server.

**Cause:** The two parts of the page were written separately; part C says the password must stay the same.

**Fix:** A new part F gives the order: remove the server's role, stop it, change every secret except the backup password, then check and restore. Commit 407f7ff.

**Retest:** 31/12/2026, Claude: a test holds both steps in the page. The commands are walked at the rehearsal (PT-B.4).


<a id="def-082"></a>

## DEF-082: Long text made for it can hold up the app for minutes

**Found:** 31/12/2026 by Claude, the security review of v0.1.2 · **Case:** TC-MAIL-30 · **Browser:** None: found by reading the code · **Severity:** High · **Status:** Fixed and retested, released in v0.1.3

**Steps to reproduce**

1. Send a message of 100,000 characters that repeats one short piece, such as empty lines or a quote mark.

**Expected:** It is read in about a second.

**Actual:** The functions that read forwarded headers, planted words, line numbers and PO numbers had not finished after 8 seconds and would need minutes. The time grew with the square of the length.

**Cause:** Neighbouring parts of several patterns could share the same blanks, or run on into the next line, so every split was tried.

**Fix:** The patterns are rebuilt so no two parts share blanks and none crosses a line. Writing the test found two more slow ones than the review: the table header check and the PO label. Commit 76a3bb2.

**Retest:** 31/12/2026, Claude: the timing test passes, and fails with each old pattern put back.


<a id="def-083"></a>

## DEF-083: A mark hidden inside another header could count as proof of inside mail

**Found:** 31/12/2026 by Claude, the security review of v0.1.2 · **Case:** TC-LEARN-02 · **Browser:** None: found by reading the code · **Severity:** Medium · **Status:** Fixed and retested, released in v0.1.3

**Steps to reproduce**

1. Put a lone line break and Microsoft's mark inside a Subject.

**Expected:** It proves nothing.

**Actual:** The app's reader took it as a header of its own.

**Cause:** Python's mail reader ends a line at a lone line break; mail servers do not.

**Fix:** The mark must be a whole header line of its own. Commit 76a3bb2.

**Retest:** 31/12/2026, Claude: a test with five kinds of line break; two of them fail without the fix.
