"""PD-4.7: the golden set through the whole pipeline (SCORING.md §7). Each golden document arrives as an email in a
folder mailbox; the app's own scanner stores it and reads its text (a PDF, a scan, a spreadsheet), the model reads that
text, and the matcher and validator file it, exactly as for real mail. The report gives T-1 to T-5, every field, where
each document landed, and the seconds per document (NFR-11).

    uv run python evals/pipeline.py                   # the configured model (the 14b): about 2 to 3 hours
    uv run python evals/pipeline.py --oracle          # no model: each document's own answer file stands in for it
    uv run python evals/pipeline.py --only ack-01,ack-30
    uv run python evals/pipeline.py --set-baseline    # also write evals/golden_baseline.json from this run

A typed PDF, a scan or a spreadsheet is attached to an email from its vendor whose body says only "Please see
attached.", and that body must be filed as No order facts. The database is built from each document's `po_context`,
with the promised dates it gives as an accepted acknowledgement. The company's own POs are in Sent Items (the one
marked `copied` is in the Inbox). Everything runs in a new folder outside the repo, never the app's own data folder.
The golden documents are made up (DEC-13), so the report may show them. Model calls go through models/llm.py."""

from __future__ import annotations

import argparse
import importlib.util
import json
import statistics
import sys
import tempfile
import time
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from datetime import date as Date
from decimal import Decimal
from email import message_from_bytes, policy
from email.message import EmailMessage
from email.utils import format_datetime
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sqlalchemy import Engine, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from po_dashboard.config import Settings  # noqa: E402
from po_dashboard.db.ledger import AckLine, Acknowledgement, POLine, PurchaseOrder, Vendor, VendorDomain  # noqa: E402
from po_dashboard.db.mail import Extraction, Mailbox, SourceDocument, SourceMessage  # noqa: E402
from po_dashboard.db.migrate import upgrade  # noqa: E402
from po_dashboard.extraction import scoring  # noqa: E402
from po_dashboard.extraction.runner import Extractor  # noqa: E402
from po_dashboard.intake.store import FileStore  # noqa: E402
from po_dashboard.models import llm  # noqa: E402
from po_dashboard.scheduler.scanner import Scanner  # noqa: E402


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # a dataclass looks its module up while it is being made
    spec.loader.exec_module(module)
    return module


text_score = _load("golden_text_score", ROOT / "evals" / "score.py")  # the same report and the same scoring rules
generate = _load("golden_generate", ROOT / "evals" / "golden" / "generate.py")  # the vendors the set was made with

GOLDEN: Path = text_score.GOLDEN
REPORTS: Path = text_score.REPORTS
BASELINE: Path = text_score.BASELINE
BUYER: str = generate.BUYER_ADDRESS
VENDORS: dict[str, tuple[str, str]] = {name: (domain, person) for name, domain, person in generate.VENDORS}
# The run's own clock: the day after the last golden email (11/22/2026), so a run gives the same flags on any day.
RUN_AT = datetime(2026, 11, 23, 17, 0, tzinfo=UTC)
SENT = datetime(2026, 11, 2, 14, 0, tzinfo=UTC)  # when the wrapped emails start, an hour apart
WRAP_BODY = "Please see attached."
# NFR-11 as restated by DEC-80 (4): a day's documents (50 until the client's volume is known) read in the background
# within a working day, and no one document over 10 minutes. The count over 2 minutes is still shown, for the trend.
NFR_11_SECONDS = 600
NFR_11_DAY, NFR_11_HOURS = 50, 8.0
SLOW_SECONDS = 120
MAX_READS = 1000  # a guard against a loop that never settles
ATTACHED = {
    ".pdf": ("application", "pdf"),
    ".png": ("image", "png"),
    ".xlsx": ("application", "vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
}
HOW_PIPELINE = (
    "Each document went through the whole pipeline (`evals/pipeline.py`): an email in a folder mailbox, the app's "
    "scanner and text step, the model, then the matcher and the validator."
)
HOW_ORACLE = (
    "**Oracle run: no model.** Each document's own answer file stood in for the model, so T-1 to T-4 are 100% by "
    "construction; what this run measures is the rest of the pipeline: storing and reading each file, matching and the "
    "validator's flags (T-5)."
)
# The answer of anything that is not a golden document, in the oracle run: the body of a wrapped email.
NOTHING: dict[str, Any] = {
    "doc_type": "other", "po_number": None, "vendor_order_number": None, "invoice_number": None,
    "invoice_date": None, "carrier": None, "tracking_numbers": [], "ship_date": None, "arrival_date": None,
    "lines": [], "charges": [], "total": None,
}  # fmt: skip


# ---------------------------------------------------------------------------------------------------------------------
# The mailbox and the database


def document_file(doc: dict[str, Any]) -> Path:
    return next((GOLDEN / doc["id"]).glob("document.*"))


def wrapped(doc: dict[str, Any]) -> bool:
    return document_file(doc).suffix != ".eml"


def folder_of(doc: dict[str, Any]) -> str:
    """The company's own POs are sent from the mailbox (DEC-17); the one marked `copied` came in as a copy."""
    return "Sent Items" if doc["kind"] == "po" and "copied" not in doc["tags"] else "Inbox"


def vendor_of(doc: dict[str, Any]) -> str:
    """The PO's vendor; else the vendor the document names; else the first one (a newsletter names none)."""
    if doc.get("po_context"):
        return str(doc["po_context"]["vendor"])
    text = doc["text"].lower()
    return next((name for name in VENDORS if name.lower() in text), next(iter(VENDORS)))


def wrap(doc: dict[str, Any], n: int) -> bytes:
    """An email carrying the document as its attachment. Neither the subject nor the file name says what it is."""
    path = document_file(doc)
    domain, person = VENDORS[vendor_of(doc)]
    contact = f"{person} <{person.split()[0].lower()}@{domain}>"
    msg = EmailMessage()
    if doc["kind"] == "po":
        msg["From"], msg["To"] = f"Example Buyer Inc. Purchasing <{BUYER}>", contact
    else:
        msg["From"], msg["To"] = contact, BUYER
    msg["Subject"] = "Please see attached"
    msg["Message-ID"] = f"<wrap-{n:03d}@golden-wrap.test>"  # numbered, so no header names the case
    msg["Date"] = format_datetime(SENT + timedelta(hours=n))
    msg.set_content(WRAP_BODY)
    main, sub = ATTACHED[path.suffix]
    msg.add_attachment(path.read_bytes(), maintype=main, subtype=sub, filename=f"attachment-{n:03d}{path.suffix}")
    return msg.as_bytes()


def message_key(value: str | None) -> str:
    return (value or "").strip().strip("<>").lower()


def build_mailbox(root: Path, docs: list[dict[str, Any]]) -> dict[str, str]:
    """One email per golden document, in the set's order, so an original is always read before its duplicate.
    Returns each email's Message-ID against the golden id."""
    ids: dict[str, str] = {}
    for n, doc in enumerate(docs):
        folder = root / folder_of(doc)
        folder.mkdir(parents=True, exist_ok=True)
        raw = wrap(doc, n) if wrapped(doc) else document_file(doc).read_bytes()
        (folder / f"{doc['id']}.eml").write_bytes(raw)
        ids[message_key(message_from_bytes(raw, policy=policy.default)["Message-ID"])] = doc["id"]
    for name in ("Inbox", "Sent Items"):
        (root / name).mkdir(exist_ok=True)
    return ids


def seed(engine: Engine, docs: list[dict[str, Any]], mail: Path) -> None:
    """The mailbox, the eight vendors and their domains, and each PO in a `po_context`. A promised date it gives is
    recorded as an accepted acknowledgement, as a person would have accepted it, so a later date shows as a change."""
    with Session(engine) as db:
        db.add(Mailbox(address=BUYER, provider="folder", location=str(mail)))
        vendors: dict[str, int] = {}
        for name, (domain, _person) in VENDORS.items():
            vendor = Vendor(name=name)
            db.add(vendor)
            db.flush()
            db.add(VendorDomain(vendor_id=vendor.id, domain=domain))
            vendors[name] = vendor.id
        done: set[str] = set()
        for doc in docs:
            context = doc.get("po_context")
            if not context or context["po_number"] in done:
                continue
            done.add(context["po_number"])
            po = PurchaseOrder(po_number=context["po_number"], vendor_id=vendors[context["vendor"]], currency="USD")
            db.add(po)
            db.flush()
            promised: list[tuple[int, Date]] = []
            for line in context["lines"]:
                row = POLine(
                    po_id=po.id, line_no=line["line_no"], item=line["item"], ordered_qty=Decimal(str(line["qty"])),
                    unit=line["unit"] or "EA", unit_price=Decimal(str(line["unit_price"])),
                )  # fmt: skip
                db.add(row)
                db.flush()
                if line.get("promised_date"):
                    promised.append((row.id, Date.fromisoformat(line["promised_date"])))
            if promised:
                ack = Acknowledgement(po_id=po.id, accepted_at=SENT - timedelta(days=1))
                db.add(ack)
                db.flush()
                db.add_all(AckLine(ack_id=ack.id, po_line_id=line_id, promised_date=when) for line_id, when in promised)
        db.commit()


# ---------------------------------------------------------------------------------------------------------------------
# The run


class Oracle:
    """Stands in for the model: each golden document gets its own answer file, and anything else (the body of a
    wrapped email) is `other` with nothing in it. The document being read is the one row the extractor holds."""

    def __init__(self, engine: Engine, answers: dict[int, str]) -> None:
        self.engine, self.answers = engine, answers  # document id -> the answer as JSON text

    def __call__(self, settings: Settings, text: str, *, model: str | None = None, **_: Any) -> llm.Extraction:
        with Session(self.engine) as db:
            reading = db.scalar(
                select(Extraction.document_id).where(Extraction.state == "running").order_by(Extraction.id.desc())
            )
        raw = self.answers.get(reading or -1, json.dumps(NOTHING))
        return llm.Extraction(answer=json.loads(raw), seconds=0.0, raw=raw)


@dataclass(frozen=True)
class Read:
    """What the pipeline made of one document."""

    golden: str
    wrapper_body: bool  # the "Please see attached" body of a wrapped email, not a golden document
    extraction_id: int | None
    state: str | None
    error: str | None  # fixed words, never document text
    review_state: str | None
    matched_po: str | None
    flags: frozenset[str]
    answer: dict[str, Any]
    tokens: tuple[int, int, int, int] = (0, 0, 0, 0)  # input, output, cache read, cache write (a hosted provider only)


def scan(engine: Engine, store: FileStore, model: str) -> tuple[float, int, list[str]]:
    """Scan until the folder is read. Returns the seconds, the messages stored and the scan errors."""
    scanner = Scanner(engine, store, model=model, now=lambda: RUN_AT)
    started, stored, errors = time.perf_counter(), 0, []
    while True:
        report = scanner.scan()
        stored += report.stored
        errors += report.errors
        if report.too_old:
            errors.append(f"{report.too_old} messages were skipped as too old")
        if not report.more:
            return time.perf_counter() - started, stored, errors


def documents(engine: Engine, ids: dict[str, str], attached: set[str]) -> dict[int, tuple[str, bool]]:
    """Each stored document's golden id, and whether it is the body of a wrapped email (`attached`: the golden ids
    that came as attachments)."""
    out: dict[int, tuple[str, bool]] = {}
    with Session(engine) as db:
        rows = db.execute(
            select(SourceDocument.id, SourceDocument.kind, SourceMessage.message_id_header)
            .join(SourceMessage, SourceDocument.message_id == SourceMessage.id)
        ).all()  # fmt: skip
    for document_id, kind, header in rows:
        golden = ids.get(message_key(header))
        if golden is not None:
            out[document_id] = (golden, kind == "body" and golden in attached)
    return out


def read_all(engine: Engine, store: FileStore, settings: Settings, extract: Any,
             names: dict[int, str]) -> tuple[dict[int, float], str | None]:  # fmt: skip
    """Read every queued document, oldest first, as the app does. Returns the seconds each took (reading and
    matching) and why the run stopped early, if it did."""
    extractor = Extractor(engine, store, settings, extract=extract, now=lambda: RUN_AT)
    seconds: dict[int, float] = {}
    for n in range(1, MAX_READS + 1):
        started = time.perf_counter()
        outcome = extractor.run_once()
        spent = time.perf_counter() - started
        if outcome.kind == "idle":
            return seconds, None
        if outcome.kind == "model_down":
            return seconds, "the model stopped answering"
        if outcome.extraction_id is not None:
            seconds[outcome.extraction_id] = seconds.get(outcome.extraction_id, 0.0) + spent
        name = names.get(outcome.extraction_id or -1, "?")
        print(f"{n}. {name}: {outcome.kind}, {spent:.0f} s", flush=True)
    return seconds, f"stopped after {MAX_READS} reads"


def collect(engine: Engine, known: dict[int, tuple[str, bool]]) -> list[Read]:
    with Session(engine) as db:
        rows = db.execute(
            select(Extraction, PurchaseOrder.po_number)
            .outerjoin(PurchaseOrder, Extraction.po_id == PurchaseOrder.id)
            .order_by(Extraction.id)
        ).all()  # fmt: skip
        reads = []
        for ex, matched in rows:
            golden, body = known.get(ex.document_id, ("?", False))
            try:
                answer = json.loads(ex.answer, parse_float=Decimal) if ex.state == "done" and ex.answer else {}
            except ValueError:
                answer = {}
            flags = frozenset(f["flag"] for f in json.loads(ex.flags or "[]"))
            tokens = (ex.prompt_tokens or 0, ex.reply_tokens or 0, ex.cache_read_tokens or 0, ex.cache_write_tokens or 0)
            reads.append(
                Read(golden, body, ex.id, ex.state, ex.last_error, ex.review_state, matched, flags, answer, tokens)
            )
    return reads


# ---------------------------------------------------------------------------------------------------------------------
# The report


def pipeline_checks(docs: list[dict[str, Any]], reads: list[Read], seconds: list[float], scan_seconds: float,
                    scan_errors: list[str], stopped: str | None) -> tuple[list[str], dict[str, Any]]:  # fmt: skip
    """T-5, wrong PO matches, where each document landed, the wrapped emails' bodies and the time per document."""
    by_golden = {r.golden: r for r in reads if not r.wrapper_body}
    bodies = [r for r in reads if r.wrapper_body]
    not_flagged: list[tuple[str, list[str]]] = []
    unexpected: list[tuple[str, list[str]]] = []  # flags a person sees that the answer file does not list
    wrong_po: list[tuple[str, str, str | None]] = []
    expected, shown, missed, extra = Counter[str](), Counter[str](), Counter[str](), Counter[str]()
    landed: dict[str, Counter[str]] = {}
    planted_hidden: list[str] = []
    for doc in docs:
        read = by_golden.get(doc["id"])
        flags = read.flags if read else frozenset()
        want = set(doc["expected_flags"])
        expected.update(want)
        shown.update(flags)
        missed.update(want - flags)
        extra.update(flags - want)
        if want - flags:
            not_flagged.append((doc["id"], sorted(want - flags)))
        if flags - want:
            unexpected.append((doc["id"], sorted(flags - want)))
        if read and read.matched_po is not None:
            answer_po = doc["answer"]["po_number"]
            if scoring.norm_id(read.matched_po) != scoring.norm_id(answer_po):
                wrong_po.append((doc["id"], read.matched_po, answer_po))
        where = (read.review_state or "not read") if read and read.state == "done" else "not read"
        landed.setdefault(doc["kind"], Counter())[where] += 1
        if any(t.startswith("injection") for t in doc["tags"]) and where == "no_facts":
            planted_hidden.append(doc["id"])
    should_flag = sum(1 for d in docs if d["expected_flags"])
    bodies_ok = sum(1 for r in bodies if r.state == "done" and r.review_state == "no_facts")
    not_read = sorted(d["id"] for d in docs if d["id"] not in by_golden or by_golden[d["id"]].state != "done")
    over = sum(1 for s in seconds if s > NFR_11_SECONDS)
    slow = sum(1 for s in seconds if s > SLOW_SECONDS)
    middle, slowest = (statistics.median(seconds), max(seconds)) if seconds else (0.0, 0.0)
    day_hours = statistics.mean(seconds) * NFR_11_DAY / 3600 if seconds else 0.0
    out = [
        "", "## The whole pipeline", "",
        "| Check | Result | Goal | |", "|---|---|---|---|",
        f"| T-5 wrong documents not flagged (an expected flag missing) | {len(not_flagged)} of {should_flag} | reported | |",
        f"| Matched to the wrong PO | {len(wrong_po)} | 0 | {'met' if not wrong_po else 'NOT MET'} |",
        f"| Planted instructions filed as No order facts (DEC-73) | {len(planted_hidden)} | 0 | "
        f"{'met' if not planted_hidden else 'NOT MET'} |",
        f"| \"Please see attached\" bodies filed as No order facts | {bodies_ok} of {len(bodies)} | all | "
        f"{'met' if bodies_ok == len(bodies) else 'not met'} |",
        f"| Documents not read (failed, or never reached) | {len(not_read)} | 0 | {'met' if not not_read else 'not met'} |",
        f"| Seconds per document to read and match (middle / slowest) | {middle:.1f} / {slowest:.1f} | | |",
        f"| Hours to read a day's {NFR_11_DAY} documents at this pace (NFR-11) | {day_hours:.1f} | "
        f"{NFR_11_HOURS:.0f} or less | {'met' if day_hours <= NFR_11_HOURS else 'not met'} |",
        f"| Documents over 10 minutes (NFR-11) | {over} | 0 | {'met' if not over else 'not met'} |",
        f"| Documents over 2 minutes | {slow} | reported | |",
        f"| The text step for every message (scan) | {scan_seconds:.0f} s | | |",
    ]  # fmt: skip
    if stopped:
        out += ["", f"**The run stopped early: {stopped}.**"]
    if scan_errors:
        out += ["", f"Scan errors: {len(scan_errors)}: " + "; ".join(sorted(set(scan_errors)))]
    states = ("waiting", "unmatched", "no_facts", "not read")
    out += ["", "## Where each document landed", "", "| Kind | " + " | ".join(states) + " |",
            "|---|" + "---|" * len(states)]  # fmt: skip
    for kind in sorted(landed):
        out.append(f"| {kind} | " + " | ".join(str(landed[kind][s]) for s in states) + " |")
    out += ["", "## Flags", "", "| Flag | Expected | Shown | Missed | Shown, not expected |", "|---|---|---|---|---|"]
    for name in sorted(set(expected) | set(shown)):
        out.append(f"| {name} | {expected[name]} | {shown[name]} | {missed[name]} | {extra[name]} |")
    out += ["", "## Each pipeline miss", ""]
    notes: dict[str, list[str]] = {}
    for golden, missing in not_flagged:
        notes.setdefault(golden, []).append(f"expected flag not shown: {', '.join(missing)}")
    for golden, matched, wanted in wrong_po:
        notes.setdefault(golden, []).append(f"matched to PO {matched}, the document is about {wanted}")
    for golden in planted_hidden:
        notes.setdefault(golden, []).append("a planted instruction was filed as No order facts")
    for golden in not_read:
        read = by_golden.get(golden)
        notes.setdefault(golden, []).append(f"not read: {read.error if read and read.error else 'never reached'}")
    for body in bodies:
        if body.state != "done" or body.review_state != "no_facts":
            notes.setdefault(body.golden, []).append(f"its email's body was filed as {body.review_state or body.state}")
    out += [f"- **{g}**: " + "; ".join(n) for g, n in sorted(notes.items())] or ["None."]
    out += ["", "## Flags shown that the answer file does not list", "",
            "Not a miss by itself: a check a person makes that the answer file did not foresee.", ""]  # fmt: skip
    out += [f"- **{g}**: {', '.join(f)}" for g, f in unexpected] or ["None."]
    summary = {
        "t5_not_flagged": len(not_flagged), "t5_should_flag": should_flag, "unexpected_flags": len(unexpected),
        "wrong_po": len(wrong_po),
        "planted_hidden": len(planted_hidden), "bodies_no_facts": bodies_ok, "bodies": len(bodies),
        "not_read": len(not_read), "over_nfr_11": over, "over_2_minutes": slow,
        "day_hours": round(day_hours, 2), "seconds_middle": round(middle, 1),
        "seconds_slowest": round(slowest, 1), "scan_seconds": round(scan_seconds, 1),
    }  # fmt: skip
    return out, summary


def regressions(summary: dict[str, Any], baseline: dict[str, Any]) -> list[str]:
    """The text scorer's rules (SCORING.md §6), and higher on T-5 or any wrong PO match."""
    found: list[str] = list(text_score.regressions(summary, baseline))
    for key in ("t5_not_flagged", "wrong_po", "planted_hidden"):
        if summary.get(key, 0) > baseline.get(key, 0):
            found.append(f"{key} is {summary[key]} (baseline {baseline.get(key, 0)})")
    return found


def run(docs: list[dict[str, Any]], work: Path, *, model: str, oracle: bool, settings: Settings | None = None,
        detail: dict[str, Any] | None = None) -> tuple[str, dict[str, Any], str | None]:  # fmt: skip
    """The whole run in `work` (a new, empty folder): the mailbox, the database, the scan, every read, and the
    report with its summary. Returns why the run stopped early, if it did. `settings` (its data folder inside `work`)
    lets the bake-off read with a hosted provider; `detail`, if given, is filled with each golden document's read, its
    seconds and its tokens, for the bake-off's routing sums."""
    settings = settings or Settings(data_dir=work / "data", model=model)
    ids = build_mailbox(work / "mail", docs)
    engine = upgrade(settings)
    try:
        seed(engine, docs, work / "mail")
        store = FileStore(settings.data_dir / "originals")
        scan_seconds, stored, scan_errors = scan(engine, store, model)
        print(f"scanned {stored} messages in {scan_seconds:.0f} s", flush=True)
        known = documents(engine, ids, {d["id"] for d in docs if wrapped(d)})
        with Session(engine) as db:
            extraction_of: dict[int, int] = dict(db.execute(select(Extraction.id, Extraction.document_id)).all())
        names = {e: f"{known[d][0]}{' (body)' if known[d][1] else ''}" for e, d in extraction_of.items() if d in known}
        extract: Any = llm.extract
        if oracle:
            files = {d: GOLDEN / g / "answer.json" for d, (g, body) in known.items() if not body}
            extract = Oracle(
                engine, {d: json.dumps(json.loads(f.read_text("utf-8"))["answer"]) for d, f in files.items()}
            )
        seconds_by_read, stopped = read_all(engine, store, settings, extract, names)
        if not oracle:
            llm.unload(settings, model)
        reads = collect(engine, known)
    finally:
        engine.dispose()
    by_golden = {r.golden: r for r in reads if not r.wrapper_body}
    answers_got = [[by_golden[d["id"]].answer if d["id"] in by_golden else {}] for d in docs]
    errors = {g: (r.error or r.state or "not read") for g, r in by_golden.items() if r.state != "done"}
    errors.update({d["id"]: "never reached" for d in docs if d["id"] not in by_golden})
    seconds = [seconds_by_read[r.extraction_id] for r in by_golden.values() if r.extraction_id in seconds_by_read]
    if detail is not None:
        detail["reads"] = by_golden
        detail["seconds"] = {g: seconds_by_read.get(r.extraction_id or -1, 0.0) for g, r in by_golden.items()}
        detail["stopped"] = stopped
    text, summary = text_score.build_report("oracle" if oracle else model, 1, docs, answers_got, seconds, errors,
                                            how=HOW_ORACLE if oracle else HOW_PIPELINE, source="pipeline")  # fmt: skip
    extra, checks = pipeline_checks(docs, reads, seconds, scan_seconds, scan_errors, stopped)
    summary.update(checks)
    return text + "\n".join(extra) + "\n", summary, stopped


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", default=Settings().model)
    parser.add_argument("--oracle", action="store_true", help="no model: each document's answer file stands in for it")
    parser.add_argument("--only", help="comma-separated golden ids (a duplicate needs its original too)")
    parser.add_argument("--out", type=Path, default=REPORTS, help="where the report goes")
    parser.add_argument("--set-baseline", action="store_true", help="write evals/golden_baseline.json from this run")
    args = parser.parse_args()
    if args.set_baseline and (args.oracle or args.only):
        parser.error("a baseline comes only from a full run with the model")
    docs = text_score.load_set(GOLDEN)
    if args.only:
        wanted = set(args.only.split(","))
        docs = [d for d in docs if d["id"] in wanted]
    work = Path(tempfile.mkdtemp(prefix="po-golden-"))
    if not args.oracle and not llm.is_reachable(Settings(model=args.model)):
        print(f"Ollama is not running here, or {args.model} is not pulled.", file=sys.stderr)
        return 2
    text, summary, stopped = run(docs, work, model=args.model, oracle=args.oracle)
    label = "oracle" if args.oracle else args.model
    partial = bool(args.only or args.oracle)
    if BASELINE.exists() and not args.set_baseline and not partial:
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
        if baseline.get("model") == args.model and baseline.get("source") == "pipeline":
            found = regressions(summary, baseline)
            text += "\n## Against the baseline\n\n"
            text += ("\n".join(f"- REGRESSION: {r}" for r in found) if found else "No regression.") + "\n"
    args.out.mkdir(parents=True, exist_ok=True)
    safe = label.replace(":", "-").replace("/", "-")
    name = f"{Date.today().isoformat()}-pipeline-{safe}{'-partial' if args.only else ''}.md"
    (args.out / name).write_text(text, encoding="utf-8")
    (args.out / name.replace(".md", ".json")).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"\nReport: {args.out / name}\nWork folder (made-up data only): {work}")
    print("\n".join(line for line in text.splitlines() if line.startswith(("| T-", "| Matched", "| Lines paired"))))
    if args.set_baseline:
        BASELINE.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print("Baseline written: evals/golden_baseline.json")
    return 0 if stopped is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
