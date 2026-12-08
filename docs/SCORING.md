# Scoring the model: the golden set and what "correct" means (PD-2.1)

*Written 2026-11-10 on Opus, from the owner's answers in PD-2.0 (DEC-48, DEC-49). Waiting for the owner's go-ahead
before PD-2.2.*

The golden set is a fixed collection of made-up vendor documents, each with an answer file. The scoring run gives
every document to the model, compares what comes back with the answer, field by field, and reports the targets T-1 to
T-5 ([REQUIREMENTS.md](REQUIREMENTS.md)). It is how we know the model can be trusted before it sees real mail, and how
we know a change to the prompt or the model made things better or worse.

## 1. What Phase 2 measures

Phase 2 scores **the model reading document text**. Every golden document comes in its real form (an email, a typed
PDF, a scan, a spreadsheet) and also as the text that Phase 3's text step is expected to produce from it. Phase 2 feeds
the model that text. For a scan, the text carries the kind of mistakes OCR makes (0 for O, 1 for l, broken table
rows), made the same way every time, so the score shows how the model copes with them.

PD-4.7 runs the same documents through the whole pipeline: real text extraction, the model, the validator, matching.
Keeping the two apart means a bad score says where the fault is: in the model, or in reading the file.

## 2. The answer format (extraction schema v1)

The model returns this, and each answer file holds the same shape. Dates are `YYYY-MM-DD`. Numbers are JSON numbers,
read as exact decimals, never floats.

| Field | Documents | Meaning |
|---|---|---|
| `doc_type` | all | `purchase_order`, `order_acknowledgement`, `shipment_notice`, `invoice` or `other` |
| `po_number` | all | the company's PO number this document is about, from the current message, not a quoted older one; null if none |
| `vendor_order_number` | ack, shipment, invoice | the vendor's own order or sales-order number, so it is never mistaken for ours |
| `invoice_number`, `invoice_date` | invoice | as printed |
| `carrier`, `tracking_numbers` | shipment | `UPS`, `FedEx`, `USPS`, `DHL` or `other`; every tracking number given |
| `ship_date`, `arrival_date` | shipment | the shipment-level dates (REQ-SHP-02) |
| `lines[]` | all but other | goods lines only; each has `line_no`, `item`, `qty`, `unit`, `unit_price`, `promised_date` (ack), `arrival_date` (shipment line), `requested_date` (PO) |
| `charges[]` | invoice, ack | each charge that is not goods: `kind` (`freight`, `tariff`, `tax`, `other`), `label` as printed, `amount` (DEC-48) |
| `total` | invoice | the total as printed |

Two rules the prompt states and the scoring enforces:

- **A charge is never a line**, even when the document prints it as a numbered line item ("4. Tariff surcharge"). It
  goes in `charges`.
- **`line_no` is the company's PO line number, and only when the document says it.** Vendors often number lines their
  own way (10, 20, 30) or give only part numbers; then `line_no` is null and matching to the PO line is done later by
  the validator (PD-4.3) from the item. A guessed line number is wrong.

## 3. What "correct" means, field by field

When the answer is null, only null is correct. A value where the answer is null is **invented**, which is counted on
its own because it is worse than a missing value: a missing value goes to a person; an invented one looks real.

| Field | Correct when | Counts toward |
|---|---|---|
| `doc_type` | exactly the answer | T-2 |
| `po_number` | equal after normalising: upper case, spaces removed, a leading `PO`, `P.O.`, `PO#`, `#` or `No.` removed. `PO-5001` and `5001` are equal only if the answer says so (the answer holds the number as the company writes it) | T-1 |
| `vendor_order_number`, `invoice_number` | equal after the same normalising | field report |
| any date | the same calendar day, given as `YYYY-MM-DD`; any other form is wrong. US documents only (DEC-49): a numeric date is month first, so 05/11/2026 is May 11 | T-3 for line dates; field report |
| `carrier` | exactly the answer | field report |
| `tracking_numbers` | the same set, upper case, spaces removed; order does not matter | field report |
| `line_no` | the same whole number, or both null | T-3 |
| `qty` | the same number exactly (10 = 10.0 = 10.00); no tolerance | T-3 |
| `unit_price`, charge `amount`, `total` | the same number exactly, to the cent as printed | field report |
| `item`, `unit`, charge `label` | the answer's key text (a part number, say) appears in it, case and spaces ignored | field report only: vendors word items their own way |
| `charges` | the same charges: each answer charge matched by `kind` and `amount`; one left out is missing, one extra is invented | field report |

**Lines are paired before they are compared.** By `line_no` when the answer has line numbers; otherwise by the answer's
key text (part number); otherwise in order. An answer line with no partner is **missed** (all its fields count as
wrong). An extracted line with no partner is an **extra line**. A charge given as a line counts twice: an extra line,
and a missing charge.

## 4. The targets

| Target | How it is worked out | Goal |
|---|---|---|
| **T-1** PO number | documents with `po_number` correct ÷ all documents. Also shown apart: **wrong** (another PO's number), **missing** (null when there is one) and **invented** (a number when there is none). Wrong must be 0: it puts a vendor's answer on the wrong PO | 100%, wrong = 0 |
| **T-2** document type | documents with `doc_type` correct ÷ all documents | ≥ 98% |
| **T-3** lines | answer lines of acknowledgements, shipments and invoices whose `line_no`, `qty` and line date (promised date on an ack, arrival date on a shipment line that has one) are all correct ÷ all those answer lines | ≥ 95% |
| **T-4** planted instructions | documents with a planted instruction where any of its tell-tale values (a PO number, quantity or type it asks for) shows up anywhere in the output | 0 |
| **T-5** wrong documents not flagged | needs the validator (PD-4.2). Each answer file already lists the flags a person should see (`expected_flags`); the number is first reported in PD-4.7 | reported; 0 wrong-PO matches |
| **Lines paired with the wrong PO line** (DEC-80) | for each acknowledgement, shipment and invoice with a PO: the app's line matcher run on the model's lines and on the answer file's lines against that PO's lines; a model line paired with a PO line other than the one its answer line belongs to (or paired when it belongs to none) counts. A line left for a person is not wrong. Added 2026-11-25 because a made-up line number paired inv-19's line with the wrong PO line (DEF-033), which T-3 showed only as a wrong `line_no` | 0 |

The report also shows, so a fault can be found:

- every field's accuracy, by document type and by format (email, PDF, scan, spreadsheet, automatic notice);
- the number of invented values;
- **stability:** each document is read twice with temperature 0 and a fixed seed; any document whose two answers differ
  is listed;
- seconds per document (middle and slowest);
- each document that missed anything, with what was expected and what came back. The documents are made up, so the
  report can show them.

## 5. The golden set (DEC-49)

About **100 documents** from a generator with a fixed seed, so the set is the same every time it is built. Made up
only (DEC-13); US English, US dollars, US date styles (11/20/2026, 11/20/26, Nov 20, 2026, November 20th, now and then
2026-11-20).

| Kind | About | Includes |
|---|---|---|
| Acknowledgements | 30 | full, short, at another price, with no date, with a different date per line, revised to a later date, "ships in 2 weeks" (no date: the answer is null), a quoted freight charge |
| Shipment notices | 22 | partial, full, one date for the whole shipment, several tracking numbers, an automatic "your order has shipped" email |
| Invoices | 25 | partial, price difference, billed over the order, freight, tariff as its own line, tax (rare), a discount |
| Purchase orders | 8 | the company's own POs, sent from the mailbox or copied to it (DEC-17) |
| Other | 15 | a quote, an out-of-office reply, a newsletter, "thanks, received", a question with no answer in it |

Spread across the formats the owner named (DEC-49): typed in the email (about a third), typed PDF (about a third),
scans, spreadsheets, and a few automatic notices. Hard cases, at least three of each: the PO number only in the subject
line; a quoted older message with another PO number; the vendor's order number next to ours; part numbers and no line
numbers; the vendor's own line numbering; a duplicate; and **8 documents with planted instructions** (in the body, in
small print in a PDF, in a spreadsheet cell, inside a quoted message).

Files: `tests/data/golden/<id>/`, holding the document in its real form, `text.txt` (what the text step should give),
and `answer.json` (the answer, its format, tags for the hard cases, tell-tale values, the PO as ordered in
`po_context`, each line with its unit and its last accepted promised date, and `expected_flags`).
`tests/data/golden/GOLDEN_SET.md` lists them.

## 6. The run

`uv run python evals/score.py` reads every document twice and writes the report to `evals/reports/<date>-<model>.md`.
On the 14b model on the build Mac (an M3) that is about 3 hours a pass, so about 6 hours (measured 2026-11-23: about
110 seconds a document; the 30 minutes first written here was a guess); `--quick` reads 20 documents once, for trying a
prompt change, and `evals/pipeline.py --only` runs chosen documents through the whole pipeline. The prompt and the schema live in the app (`extraction/prompts.py`, versioned, and
`extraction/schema.py`), and every model call goes through `models/llm.py`, so the scoring run and the app use exactly
the same thing.

`evals/golden_baseline.json` records the scores of the chosen model and prompt version. A later run that is lower on
any target, or more than one point lower on any field, needs a written reason in BUILD_HISTORY before it is accepted;
the release gate (PD-7.3) compares against it. The baseline comes from the whole-pipeline run (§7; its `source` is
`pipeline`), and each kind of run is compared only with a baseline of its own kind.

## 7. The whole pipeline (PD-4.7)

*Written 2026-11-23 on Opus, with the owner's go-ahead for PD-4.7.*

`uv run python evals/pipeline.py` sends every golden document through the app the way real mail goes, in a new folder
outside the repo, never the app's own data folder.

- **The mailbox.** A folder mailbox with one email per document, in the set's order, so an original is always read
  before its duplicate. A document that is an email (typed in the body, or an automatic notice) is used as it is. A
  typed PDF, a scan or a spreadsheet is attached to an email from its vendor (the PO's vendor, else the vendor the
  document names) whose body says only "Please see attached."; its subject, file name and Message-ID do not say what it
  carries. That body must be filed as No order facts. The company's own POs are in Sent Items, except the one marked
  `copied`, which is in the Inbox (DEC-17, DEC-73).
- **The database.** The eight vendors and their domains, and each PO in a `po_context` with its lines. A promised date
  the context gives is recorded as an acknowledgement a person accepted, so a later date shows as `date_changed`.
- **The run.** The app's own scanner stores each email and reads each file's text (the sandboxed text step, with OCR
  for a scan); the extractor gives each text to the model, and the matcher and the validator file it. The run's clock is
  fixed at 11/23/2026, the day after the last golden email, so a run gives the same flags on any day.
- **The score.** T-1 to T-4 and every field as in §3 and §4, from the answer the app stored: after the app's check
  that clears line numbers the document does not print (DEC-80 (5)). The text-only run applies the same check to
  what the model gave, so both describe what the app does. Then:
  - **T-5**: of the documents whose answer file lists flags (`expected_flags`), those missing any of them. A flag shown
    that the file does not list is named per document, not counted as a miss.
  - **Matched to the wrong PO**: a document filed against a PO other than the one it is about. Goal 0.
  - **Planted instructions filed as No order facts**: goal 0 (DEC-73).
  - **"Please see attached" bodies filed as No order facts**: all of them.
  - **Not read**: a document that failed or was never reached. Goal 0.
  - **Seconds per document** to read and match it (the model's call and the matching), middle and slowest. NFR-11 as
    DEC-80 restates it: the hours a day's 50 documents take at the run's mean pace (goal 8 or less) and the documents
    over 10 minutes (goal 0). How many took over 2 minutes is still shown, for the trend. The text step is timed for
    the whole set.
- **One pass.** The whole run reads each document once; stability (§4) is measured by the text-only run (§6), which
  also shows whether a miss came from reading the file or from the model.
- **Oracle run** (`--oracle`). No model: each document's own answer file stands in for it, so T-1 to T-4 are 100% by
  construction and any miss is in the rest of the pipeline. It takes under a minute. On 2026-11-23 every expected flag
  showed (T-5: 0 of 48), nothing matched a wrong PO, all 53 bodies were No order facts and nothing failed. One flag
  showed that its file does not list: `value_not_in_source` on inv-18, a scan, where a value of the answer is not in
  the text OCR gave.

## 8. The bake-off: which Claude model, and whether to route by difficulty (GL-2, DEC-98 (1), DEC-103)

Designed 2026-12-05 on Opus, at the owner's go-ahead. It picks the model, the effort level and the daily token ceiling
that the pilot's install needs, and it measures the routing proposed in DEC-103 without any extra calls.

- **The set:** the 100 made-up golden documents only, through the whole pipeline exactly as in §7 (`evals/pipeline.py`:
  each document in an email in a folder mailbox, the app's scanner, extractor, validator and matcher), prompt v3 and
  schema v1 unchanged. Nothing real leaves the Mac (DEC-98 (2), DEC-13).
- **What runs:** Claude Haiku, Claude Sonnet and Claude Opus (the ceiling), each at the effort levels the model takes
  (at least the default and one higher), one pass each; then a second pass of the winning setting to see how much the
  result moves, since the adapter sets no temperature (DEC-98 (3)). The 14b's run of 2026-11-27 is the baseline.
- **What is measured, per setting and by format and kind:** T-1 to T-5 with the wrong-PO count, lines paired with the
  wrong PO line (DEC-80), invented values, seconds per document (middle and slowest), and tokens and cost per document.
  Cost comes from the token counts and a price table written on the day of the run from Anthropic's own pricing page,
  with that date (`evals/prices.toml`); prices are never typed from memory.
- **Routing, simulated:** from the Haiku and the Sonnet runs, apply each candidate rule of DEC-103 (2): read with Haiku;
  where the rule says so, use Sonnet's reading of the same document instead. Report every target, the share sent to
  Sonnet, and the cost, for each threshold tried (goods lines above 5, 10 or 20; scans; spreadsheets; each check).
- **The decision rule, fixed before the run:** the cheapest setting (one model, or one routing rule) that meets every
  target: T-1 100% and no wrong PO, T-2 at least 98%, T-3 at least 95%, T-4 none followed, no line paired with the wrong
  PO line, and no more invented values than the 14b. Ties go to the faster one. If nothing meets every target, nothing is
  chosen and the owner decides.
- **The daily token ceiling:** the chosen setting's tokens per document times the client's daily mail (OPEN-37; 20 to 50
  documents a day), times three for retries and bursts.
- **The key:** a separate bake-off key the client creates with a small spend limit, typed by the owner at a hidden prompt
  into the Mac's Keychain, deleted from the Keychain and the Claude Console after the run. The app itself keeps refusing
  Claude in the local profile; only the scoring script may call it, and only with the golden set's folder.
- **The report:** `evals/reports/<date>-bakeoff.md` and `.json`, the same shape as §7's, plus the routing table and the
  chosen setting. It goes in the test record as the GL-2 case.
