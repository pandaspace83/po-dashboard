# Prompts, standards and reviews: where each one lives

Written 2026-12-05 (housekeeping review). One page that names every prompt the app sends to a model, every standard the
work follows, and every security review done, each with the file that holds it. It points; it does not copy, so the
file named is always the truth.

## 1. Prompts the app sends to a model

All model calls go through one door, `src/po_dashboard/models/llm.py` (NFR-10, DEC-98 (4)), and every call records its
model, provider, tokens, retries and request id. Document and question text is **fenced as data** in every prompt
(`<<<DOCUMENT … DOCUMENT>>>`, `<<<QUESTION … QUESTION>>>`, `<<<RECORDS … RECORDS>>>`) and a marker inside the text is made
harmless, so the text can never close its own fence or give an order (DEC-09). A prompt changes only with a new version
number, a new score on the golden set or the question set, and a note in [SCORING.md](SCORING.md).

| Name | File | Version | What it does | Who calls it | How it is scored |
|---|---|---|---|---|---|
| **Extraction (document reading)** | [src/po_dashboard/extraction/prompts.py](../src/po_dashboard/extraction/prompts.py) (`SYSTEM`, `fence`) | **3** (v1 2026-11-04, v2 2026-11-23, v3 2026-11-25: the history is in the file's comments) | Reads one purchasing document (PO, acknowledgement, shipment notice, invoice, other) and returns the facts as JSON against [schema.py](../src/po_dashboard/extraction/schema.py) | `extraction/runner.py` through the gateway | `evals/pipeline.py` on the golden set, targets T-1 to T-5 ([SCORING.md](SCORING.md) §6, §7; report in `evals/reports/`) |
| **Intent classification** | [src/po_dashboard/assistant/prompts/intent_classification.md](../src/po_dashboard/assistant/prompts/intent_classification.md) | 1 | Sorts one question to the assistant into up to 3 parts (ask, summarize, draft, clarify, unsupported) with the identifiers it states; never answers | `assistant/classify.py` | `evals/assistant/questions.json`, `evals/assistant/score.py` (TC-AS-09, TC-AS-10) |
| **Question rewriting** | [src/po_dashboard/assistant/prompts/query_rewriting.md](../src/po_dashboard/assistant/prompts/query_rewriting.md) | 1 | Replaces "it" and "that PO" with the record an earlier answer cited; returns the question unchanged when unsure | `assistant/rewrite.py` | the same question set |

**Not prompts, on purpose** (so there is no model to mislead): the drafted vendor follow-ups are fixed templates filled by
code ([ledger/drafts.py](../src/po_dashboard/ledger/drafts.py), PD-5.3, tone approved by the owner); the assistant's
everyday replies ("hello", "thanks") are fixed strings ([assistant/replies.toml](../src/po_dashboard/assistant/replies.toml),
DEC-79, approved by the owner 2026-11-24); every number in an answer is copied from the records by code.

**Written but not built yet:** the Phase 10 prompts for the learned rules and the resolver agent (DEC-94, DEC-95, PD-10.0:
the owner is writing them); the Claude bake-off (GL-2) re-uses the extraction prompt above unchanged so the scores compare.

## 2. The standards the work follows

| Standard | Where it is written | What checks it |
|---|---|---|
| **Project rules** (plan first, documentation before every phase, mail read-only, documents are data, real documents never in Git, the client's boundary, secrets, git, the test record) | [CLAUDE.md](../CLAUDE.md) in this repo, and the decisions it names ([DECISIONS.md](DECISIONS.md): DEC-07, 09, 13, 25, 89, 97, 98, 100, 101) | the pre-commit guard `scripts/pre-commit`, CI, and the tests named in each decision |
| **The owner's rules for every project** (what goes to GitHub, where files live, which model fits which task, the engineering checklist) | `~/.claude/CLAUDE.md` on the owner's Mac (laptop only: it is the owner's own, not part of this project) | `scripts/pre-commit`, the owner's review of each commit |
| **Code standards** | `pyproject.toml`: ruff (`E F I B UP S`: style, imports, bugs, modern Python, security rules; 120 columns) and mypy `strict`; tests for every change; no new library without a reason; the web screens follow DEC-45 | CI, on every push: ruff, mypy, the whole suite on macOS and on Linux |
| **Engineering standards** | the owner's 111-topic checklist `~/.claude/engineering-checklist.md` (laptop only), and this project's answer to it in [ENGINEERING_REVIEW.md](ENGINEERING_REVIEW.md) | the review itself, refreshed before go-live (OPERATIONS §17 G) |
| **Test standards** | every case in [test-evidence/test_record.toml](../test-evidence/test_record.toml) (IDs never renumbered; a failure is a `DEF-nnn` the moment it is found), built into [TEST_CASES.md](../test-evidence/TEST_CASES.md) | `scripts/test_record.py` in CI (a case that names a test that does not exist fails the build) |
| **Documentation standards** | the documentation pass before each phase (DEC-25): requirements, decisions, architecture, plan, audit, runbook | the owner's go-ahead on [PLAN.md](PLAN.md); [AUDIT.md](AUDIT.md) refreshed at each phase end |
| **Security scans** | `.github/workflows/security.yml`, `scripts/osv_scan.sh`, `.gitleaksignore`; ARCHITECTURE §18.9 | zizmor and OSV-Scanner on each push and every Monday; Gitleaks over the whole history (TC-SEC-07 to 09) |
| **Security standards** | [ARCHITECTURE.md](ARCHITECTURE.md) §10 (security and privacy: sign-in, CSRF, headers, hostile files, DEC-53), §18.2 (the reader container), §18.4 (secrets) | the security tests (`tests/test_hostile.py`, `test_customer_security.py`, `test_reader_service.py`, `test_mail_readonly.py`, `test_support.py`), the real-documents guard, CI |

## 3. Reviews done

| When | What | Who | Where it is recorded |
|---|---|---|---|
| 2026-11-10 to 11 | Engineering review against the 111-topic checklist: concurrency bugs, backups, logging | nine read-only review agents, then Claude | [ENGINEERING_REVIEW.md](ENGINEERING_REVIEW.md) |
| 2026-11-11 | Hostile mail: bombs, loops, planted instructions (PD-3.6, DEC-53) | Claude on Opus | DEC-53, the "Hostile mail" cases in the test record, [BUILD_HISTORY.md](BUILD_HISTORY.md) |
| 2026-11-13 | Assistant Stage 1 design review with the owner (PD-9.7) | Claude on Opus, the owner | PLAN PD-9.7 |
| 2026-11-16 | Security review of the assistant's Stage 2 (PD-9.13): the write path, planted instructions in records, roles, outside connections, load | Claude on Opus | PLAN PD-9.13, ARCHITECTURE §17 |
| 2026-12-02 | Four architecture reviews before go-live (three by ChatGPT, one by Claude), each claim checked against the code | the owner and Claude | DEC-97 to DEC-102 |
| 2026-12-03 | Security review of the document reader (GL-3): five defects found and fixed (DEF-045 to DEF-049) | Claude on Opus | BUILD_HISTORY, [test record](../test-evidence/DEFECTS.md) |
| 2026-12-05 | Housekeeping review: plan against what was built, documents against the code, audit trail coverage, the prompts | Claude | this file, PLAN, AUDIT |
| 2026-12-11 | Security review before the first tag: the reader, the secrets, the gate, the AI gateway, the install and support scripts, the Windows side and the release workflow; six findings fixed (WSL's Windows account, Windows localhost, release waits for all four checks, base images pinned, DEF-058, interop check) | Claude on Opus | OPERATIONS 17 item 8, PLAN GL-5, DEF-058, TC-OPS-22 |
| 2026-12-19 | Security review of the cloud sign-in (PT-B.2): the Microsoft flow and token check, who gets in, break-glass, Caddy, the server's first-start file, the logs; no way in found, four findings fixed (DEF-063 to DEF-066) | Claude on Opus | PLAN PT-B.2, ARCHITECTURE §19.3 and §19.4, [test record](../test-evidence/DEFECTS.md), TC-OPS-26 |
| **Still to do** | The first run of the pilot's set-up on the PC (GL-5); the sender-trust rule (PD-10.4); the first automatic decision (PD-10.9); the production server (GL-7) | Claude on Opus | PLAN |

## 4. The owner's own briefs

The messages the owner wrote to direct the build (what to build, why, the answers to each question) are the owner's own
working notes, and some name the client. They are **kept on the owner's Mac only**, outside Git, in
`real-docs/prompt-library/` (one file per brief, named by date and subject, with an index). What those briefs decided is
in the public record: [DECISIONS.md](DECISIONS.md) (every decision with its date and who decided) and
[BUILD_HISTORY.md](BUILD_HISTORY.md).
