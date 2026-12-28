# Engineering review against the owner's 111-topic checklist

2026-11-10 to 2026-11-11, refreshed 2026-12-05 and **2026-12-11 (the go-live report, last section)** · written for the owner · the rule book is `~/.claude/engineering-checklist.md` and is run for
every new project.

**Method.** Nine read-only review agents, one per theme, read the code, the tests and the docs. Each gave every topic a
verdict for *this* project: **Needed now**, **Needed later** (with a phase or trigger) or **Not applicable** (with the
reason). Claude then did the small, safe fixes and checked each with a test. Nothing was pushed. The project is one app on
one always-on office Mac for a few people (DEC-28), local only (DEC-01), so most large-system topics do not apply, and the
report says so instead of padding.

## The short version

- **Real bugs found and fixed (concurrency):** a double click or two simultaneous submits of an invoice ended in a 500
  error, and `INV-1` and `inv-1` could both be stored; two people closing the same line both "succeeded" and the second
  overwrote who closed it; wrong-password counting could undercount under parallel guesses; every request wrote the
  session row.
- **The biggest gap, now closed: backups.** Stored originals cannot be recreated once the mailbox has moved on, and the
  plan only said "nightly copy" (unsafe for a live SQLite file). `po-dashboard backup` and `restore` now exist, tested by
  restoring and comparing. A safety copy is also made before any migration.
- **No vulnerabilities found.** No string-built SQL, no unescaped template output, no URL fetched from content, CSRF and
  access control strong. HTTPS is the one real gap for the network step, and it is designed (PD-6.3a).
- **Logging did not exist.** Now: `logs/app.log`, a request id and timing on every response, no message text ever, with
  a test that proves it.
- **Needed soon, built into the work already planned:** retries with backoff for Gmail (PD-3.5); one scan at a time, a work
  cap and a "model down" state (PD-3.4); the queue and dead-letter columns (PD-4.0a, on the `extraction` table: DEC-54); the network hardening (PD-6.3a).

## Done in this review

| Change | Where | Proof |
|---|---|---|
| Backup and restore, online SQLite copy, manifest of hashes, refuses synced folders, never overwrites or deletes | `ops/backup.py`, `cli.py` | `tests/test_backup.py` (TC-OPS-01) |
| Safety copy before an upgrade; refuse a database from a newer app | `db/migrate.py` | `tests/test_backup.py` |
| Duplicate invoice is a message, and `INV-1` = `inv-1` in the database too (migration 0006) | `ledger/events.py` | `tests/test_concurrency.py` (TC-OPS-02) |
| Closing a line is one guarded update; the second person is told | `ledger/closing.py` | `tests/test_concurrency.py` |
| Failed sign-ins counted by the database; session row written once a minute | `auth/service.py` | `tests/test_concurrency.py` |
| Message id unique within a mailbox; messages indexed by date | migration 0006 | `tests/test_concurrency.py` |
| Model call: 5-second connect time-out, long read; `ModelUnavailable` | `models/llm.py` | `tests/test_extraction.py` (TC-OPS-03) |
| `/health` checks the database | `web.py` | `tests/test_web.py` |
| Logging, request id, `Server-Timing`, error type only | `ops/logs.py`, `auth/gate.py` | `tests/test_logging.py` (TC-OPS-04) |
| `Permissions-Policy`, `Cross-Origin-Opener-Policy`, HSTS only when HTTPS is on; CSRF cookie path | `auth/gate.py` | `tests/test_gate.py` (TC-OPS-05) |
| CI workflow, Dependabot, upper bounds on dependencies | `.github/`, `pyproject.toml` | locked install and lock check run locally |

## Verdicts by theme

**1. Traffic and edge.** Not applicable: load balancing, reverse proxy (Uvicorn serves HTTPS itself, DEC-28), API gateway,
CDN (DEC-03), WAF, DDoS (office network, no public port), TCP vs UDP, HTTP/2 and 3, gRPC, CORS (same origin; the right
setting is no CORS headers). Needed later (PD-6.3a): inbound rate limiting as a per-IP sign-in limit; DNS, meaning the
`.local` name tested from a real laptop. Needed now, with the Gmail client (PD-3.5): outbound rate limiting, meaning
`Retry-After`.

**2. Caching and data access.** Not applicable: caching of app data (it would only add stale-status risk; the 0.3 s page
test passes on 1,000 POs), cache invalidation, connection pooling (a local file), read replicas, sharding, partitioning,
build caching (`uv.lock`). Done: every foreign key is indexed; page queries are whole-table. Fixed: indexes on stored
messages. Later: the one small N+1 on the single-PO page; replication is backup (done above).

**3. Deployment and delivery.** Needed now: CI (written; runs on first push). Not applicable: Docker (the model needs the
Mac's GPU and the Keychain is out of a container's reach), Kubernetes, service discovery, autoscaling, horizontal scaling
(one process by design: now stated in OPERATIONS §7), feature flags, blue-green, canary, rolling, Terraform, Helm, cost,
cold starts of a cloud function, serverless limits. Later: rollbacks and infrastructure as code (the launchd file, PD-6.4);
vertical scaling (RAM for the 9 GB model); the slow first model call after a restart (PD-6.4). Tag a release after each phase.

**4. Resilience.** Done: idempotent intake (unique hashes), the time-out split. Needed later, in the scanner: retries and
backoff for Gmail only (the model call is deterministic and slow, so the next scan is its retry), backpressure as a work cap
per tick, health checks beyond up and down (last scan, model). Not applicable: circuit breakers, chaos engineering as a
programme (the planned crash and soak tests cover it), network partitions, leader election (one scan at a time is a lock),
liveness and readiness probes (no orchestrator), failover (a restart is the failover, via launchd), multi-region.

**5. Messaging and async.** Not applicable: pub/sub, event-driven architecture, distributed transactions and sagas (one
database; a file and a row are made safe by temp-name-and-rename and hash dedupe), WebSockets, long polling, server-sent
events, webhooks (they need a public address, which breaks local-first). Needed later: a message queue, as a database
table of pending documents (PD-4.0a); a dead letter queue, as a "failed documents" list with a retry cap and a button
(PD-4.0a); cron, as the scanner loop and launchd (PD-3.4, PD-6.4).

**6. Concurrency and consistency.** Not applicable: CAP, eventual consistency, distributed locks, garbage collection, clock
skew (the server stamps all times). Fixed: the races above. Needed later: optimistic locking, meaning a `version` column on
POs and lines with a "changed by someone else, reload" page, before several buyers edit at once over HTTPS (it needs a
migration and a decision, so it is proposed, not done); `BEGIN IMMEDIATE` and deadlock avoidance with the scanner (PD-3.4,
measured first, because it makes every read take the write lock); a server-side double-submit guard for acknowledgements
and shipments (the busy-button helps; a form nonce is the real fix, with PD-4.5). Held upload previews are bounded and
expire, so memory is fine.

**7. Observability and operations.** Done: logging, request id and timing. Needed later: metrics and observability as
structured local logs plus an admin status page (Phase 3 to 5, no outside tools, DEC-01); alerts, as the in-app
`scan_stale` (PD-5.4); a few lines of SLOs in OPERATIONS once live; throughput and tail latency as documents per hour and
the slowest extraction (Phase 4). Not applicable: distributed tracing, error budgets, P99 (too few requests). Incidents and
postmortems: the defect log is the blameless record; add a live-incident section at go-live; name who restarts and logs in
to the office Mac (OPERATIONS §3).

**8. Security.** Done and strong: access control, CSRF, SQL injection, XSS, SSRF, private files; OAuth (PD-3.5:
`state`, PKCE, fixed redirect, re-checked on Opus in PD-3.6); the Keychain through `keyring` (PD-3.5); hostile mail and
attachments (PD-3.6, DEC-53: each document read in a sandboxed process with time and memory limits, headers parsed
from raw bytes, a cap on MIME parts, five image formats only). Needed later: TLS and encryption in transit (PD-6.3a,
with the coupling checks listed there); a FileVault check; a malware scan is still open (ARCHITECTURE §10). Not
applicable: JWT rotation (server-side sessions), IAM beyond the two roles.

**9. Data lifecycle and versioning.** Done: online backup, restore test, safety copy before an upgrade, a refusal of a
newer database, dependency upper bounds. Later: nightly schedule, off-Mac copy and pruning with the owner's yes (PD-6.5);
downgrade tests for each migration (add as migrations grow); semantic version and a tag at go-live, shown on the health
strip. Not applicable: API versioning (internal; the extraction prompt and schema are versioned already).

## What was deliberately not done, and why

- **`BEGIN IMMEDIATE` on every transaction:** it would make plain page views take the write lock. Do it with the scanner
  (PD-3.4) and measure.
- **A polling pause for hidden tabs:** HTMX's filter expression needs script evaluation, which the strict page policy
  forbids (`allowEval` is off).
- ~~A `version` column for optimistic locking~~ **Done 2026-11-11 (DEC-52, TC-OPS-06):** on `vendor` and `po_line`; migration 0007.
- **Pruning old backups:** removing files needs the owner's yes (global rule).
- **Pinning CI actions to commit SHAs:** needs network access to read the SHAs; do it at the first push.

## Refresh, 2026-12-05 (housekeeping review; the full 111-topic report is still due before go-live, OPERATIONS §17 G)

What has changed since 2026-11-11, by theme, and what the repository's settings on GitHub show today.

| Theme | Since the first review | Still open |
|---|---|---|
| Reliability and recovery | Nightly encrypted restic backups with a self-check, a banner after 36 hours without one, restore from a restic copy; both containers restart themselves; the reader fails closed (documents wait) | The restore drill and the 24-hour soak on the client's PC; the second copy on an external drive |
| Security | The reader runs in its own container with no network and a fixed set of limits; secrets are read-only files, never environment variables; one-mailbox Microsoft 365 access with a refusal test; an approved-provider list; the daily token ceiling; five reviews fixed (DEF-045 to DEF-049); every changing route is on one audit list (TC-AUD-03) | The reader's Linux review on Opus and the sender-trust rule (PLAN); the approved-buyers list (PD-10.4) |
| Supply chain and release | Actions pinned by commit and updated by Dependabot; the lock file checked in CI; images pinned by digest; a release workflow that needs a green CI on the commit; secret scanning and push protection are **on**; weekly scans of the workflows (zizmor) and of known vulnerabilities (OSV-Scanner); the whole history scanned once with Gitleaks (TC-SEC-07 to 09). The runtime image upgrades every Debian package at build and takes restic from its pinned release; any issue with a published fix fails the scan (one accepted until 2027-01-20, Pillow, in `osv-scanner.toml`; DEC-112) (TC-SEC-08) | **Dependabot security updates are off** and the main branch has **no protection** (no required checks): the owner's call, see below |
| Observability | One log with ids and counts only, a request id on every response, the health banner, the support bundle and the watch (§18) | An alert from the app to a phone (the app sends nothing, DEC-07) |
| CI/CD | A macOS job and a Linux job (the whole suite through the reader container) on every push | A tagged image (first tag waits for the client visit) |
| Rate limiting, caching, queues | Unchanged: not needed for a few people on one machine; the model queue is one call at a time | Production: the app limits its own sign-in routes, no plugin at the proxy (DEC-109) |

**Two settings for the owner to decide** (neither is changed without a yes): (1) turn on *Dependabot security updates* for
the repository, so GitHub opens a pull request when a dependency has a published vulnerability (the weekly version
updates are on; security alerts are separate and off); (2) protect `main` so that a push needs the CI checks to pass.
With one person committing, (2) makes every change go through a pull request; the gain is that a broken commit cannot
reach `main`, the cost is a step on each change.

**Formatting.** `ruff format` is not part of the standard (CI runs `ruff check`, which includes import order and the
security rules, and strict `mypy`); 16 files differ from ruff's own layout because the code keeps some short
lists on one line. Nothing to fix; it is written down here so nobody reformats the tree by accident.

## The standard practices, and where each stands here (2026-12-05)

Since the first review, the project added checks the 111 topics do not name. They are now the owner's **standard
practices for every project** (themes 10 to 14 of the owner's checklist, added 2026-12-05). This is the comparison: each
practice, what this project has, and its proof.

| # | Practice | Here | Proof |
|---|---|---|---|
| 10.1 | CI on every push, lock file checked, exact versions where bytes matter | Done: macOS and Linux jobs; `uv lock --check`; Pillow, reportlab and xlsxwriter pinned exactly | `.github/workflows/ci.yml`; the golden set's byte test |
| 10.2 | Actions pinned by commit; Dependabot; major bumps tested | Done: every Action by SHA; Dependabot weekly; reportlab 5 checked for identical PDFs before taking it | `ci.yml`, `release.yml`, `security.yml`, `.github/dependabot.yml` |
| 10.3 | Downloaded tools at an exact release with a checksum in the repo | Done | `scripts/osv_scan.sh` |
| 10.4 | Gitleaks over the history; zizmor and OSV-Scanner on each push and weekly (the image strict on fixable issues); secret scanning and push protection | Done; Dependabot security updates and branch protection left for the owner | TC-SEC-07 to 09, `security.yml`, `osv-scanner.toml` |
| 10.5 | Workflows: read-only by default, extra permissions explained, no token left on disk, every file parses | Done after DEF-053 | TC-SEC-07 |
| 10.6 | Real documents and secrets never in Git: ignore, pre-commit guard, CI guard | Done | TC-SET-04, `scripts/check_no_real_docs.py` |
| 11.1 | Outside files read in a separate process, no network, limits, fails closed | Done: the reader container | TC-OPS-08, TC-OPS-14, TC-OPS-16, DEF-045 to 052 |
| 11.2 | Document text fenced in prompts; code checks every model claim; a person accepts | Done | TC-INJ-01, TC-VAL-01 to 07, DEC-09 |
| 11.3 | One model gateway; approved providers; spending ceiling; a record per call | Done | TC-OPS-09, TC-OPS-12, NFR-10 |
| 11.4 | Prompts versioned and scored on a golden set before real data | Done: prompt v3, T-1 to T-5 met | SCORING.md §7, `docs/PROMPTS.md` |
| 12.1 | Containers: non-root, read-only, no capabilities, no-new-privileges, init, limits | Done | TC-OPS-13, TC-OPS-14 |
| 12.2 | Secrets as owner-only read-only files | Done | TC-OPS-10, TC-OPS-19 (D3) |
| 12.3 | Settings checked at start by profile, refused by name | Done | TC-OPS-07, TC-OPS-19 (D1) |
| 12.4 | The whole suite inside the shipped image in CI | Done | TC-OPS-16 |
| 12.5 | Release from a tag on a green commit; digest pinning; rollback; image checked for data | Built; the first tag waits for the client visit | TC-OPS-17, `deploy/support.sh rollback` |
| 12.6 | Install script that refuses bad settings, never replaces a secret, re-runs, rehearsed | Done; the real PC waits for the visit | TC-OPS-18, TC-OPS-19 |
| 13.1 | Nightly encrypted off-machine backups, retention, self-check, stale banner, restore drill | Built and rehearsed; the drill on the PC waits for the visit. Retention fixed 2026-12-22 (DEF-068). The cloud server's backups to Azure built and proved against Azure's storage emulator (PT-B.3.2); real Azure at the rehearsal | TC-OPS-15, TC-OPS-19 (E), TC-OPS-27, TC-OPS-28 |
| 13.2 | A health banner for anything that stops work | Done | TC-HEALTH-01 to 03, NFR-05 |
| 13.3 | A support bundle without personal data, proven by planted markers; a watch | Done | TC-OPS-20 |
| 13.4 | Support access only with written OK, time-boxed, fixed commands, three off switches | Built, off by default | OPERATIONS §18, A6 |
| 13.5 | A pre-deployment checklist walked with the owner | Written; A1 to A5 ticked | OPERATIONS §17 |
| 14.1 | A test record with fixed IDs, defects logged at once, real Chrome, accessibility check | Done | `test-evidence/`, TC-ACCESS-01, 02 |
| 14.2 | Every changing route on one audit list, enforced by a test | Done | TC-AUD-03 |
| 14.3 | Documentation pass per phase; audit refreshed against the code; doc paths checked; a prompts page | Done 2026-12-05 | AUDIT.md, `docs/PROMPTS.md` |
| 14.4 | Strongest-model security review and an agent audit at milestones | Reviews done at each milestone so far; the Cloudflare skill is planned for GL-5 | PROMPTS.md §3 |

**Still open from this list:** Dependabot security updates and branch protection (the owner's call); everything marked
"waits for the client visit". The runtime image's fixable issues were closed on 2026-12-05 (TC-SEC-08).

## Go-live report, 2026-12-11 (all 111 topics, before the first tag; OPERATIONS §17 G)

Written for the owner. The project is now one app and a small reader container on the client's Windows PC for a few
people (the pilot: Tailscale in front, Claude through one gateway, mail from Microsoft 365), moving later to a cloud
server in the client's account (GL-7). **N** = needed now, **L** = needed later (when), **NA** = not applicable. "Done"
says what proves it; nothing marked done is a promise about the PC itself, which has not been touched yet.

**Needed now, before real data (the short list).**
1. **Disk encryption on the client's PC** (C1): BitLocker is off today. Turn it on, and the client keeps the recovery key.
2. **The Windows account for WSL** (C6, from today's security review): kept for the app only, not an administrator.
3. **Windows localhost forwarding off** (C4): done in the script, proved at the PC.
4. **The first run of the pilot's scripts at the PC:** the install script was rehearsed in Ubuntu, and the three
   PowerShell scripts have never run (no PowerShell on the Mac); their first run is at the PC.
5. **A restore drill and a restart test on the PC** (E, C5), then the 24-hour soak with a restart.
6. **Accepted advisories: none left** (2026-12-21). `orjson` went out with LangGraph 1.3.4 (DEC-108); restic is built
   from source with Go's fixes, which removed its eight (PT-B.3.1, DEC-111).
7. **The tag `v0.1.0`**, which is the release workflow's first real run; it now waits for all four checks.

**1. Traffic and edge.** Rate limiting: **done** for sign-in (failed attempts counted by the database, lockout); **L**
for production, in the app's own sign-in routes, not at the proxy (DEC-109). Load balancer, API gateway, CDN, edge caching, WAF, DDoS, HTTP/2 and 3, gRPC, TCP vs
UDP: **NA** (one machine, no public address; Funnel is never used). Reverse proxy: **done** for the pilot (Tailscale
`serve` on the same machine); Caddy is **L** (GL-7). DNS: **done**, the PC's tailnet name, checked by the install
script's `--host` and by `tailscale-setup.sh`. CORS: **NA** (same origin; no CORS headers is the right setting).

**2. Caching and data access.** Caching and cache invalidation: **NA** for data (only a 60-second cache of the upload
reminder, which cannot make a status stale). Indexing: **done** (every foreign key; the stored-message dates). Query
optimization and N+1: **done**, with one small N+1 left on the single-PO page, **L** if a PO ever has hundreds of lines.
Connection pooling, read replicas, sharding, partitioning: **NA** (one SQLite file). Replication: **done** as backups.
Build caching: **done** (`uv.lock`, Docker layers).

**3. Deployment and delivery.** CI/CD: **done** (macOS and Linux jobs, scans; release by tag only, now needing all four
checks). Docker: **done** (two containers, one image). Kubernetes, service discovery, autoscaling, horizontal scaling,
blue-green, canary, rolling, Helm, serverless limits, cold starts: **NA** (one instance by design; an update is a restart).
Vertical scaling: **NA** now that the model is remote (the PC has 16 GB and the app needs little). Feature flags: **NA**.
Rollbacks: **done** (the previous image digest is kept; `support.sh rollback`; a safety copy before a migration).
Infrastructure as code: **done** for the pilot (`install.sh`, `compose.yaml`, the PowerShell scripts); Bicep **L**
(GL-7; chosen over Terraform in the PT-B.0 design, ARCHITECTURE §19.9, 2026-12-15). Cost optimization: **done** (a daily token ceiling, a spending limit at the provider, the bake-off before
choosing a model).

**4. Resilience.** Timeouts: **done** (short connect, long read). Retries and exponential backoff: **done** (Graph's
`Retry-After`; the Anthropic client's delay). Idempotency: **done** (document hashes, message ids unique per mailbox).
Backpressure: **done** (the daily ceiling, one document at a time, a work cap per scan). Health checks and liveness:
**done** (`/health`, the container health checks, the in-app banner). Failover: **done** in the only form that applies,
`restart: unless-stopped` plus the Windows task that starts WSL at boot (**N** to prove at the PC). Circuit breakers: **NA**
(a provider that is down puts documents in a waiting state with a banner, which is the breaker). Chaos engineering: **L**,
as the restart test and the soak at the PC. Network partitions, leader election, multi-region: **NA**.

**5. Messaging and async.** Message queue: **done** as the extraction table. Dead letter queue: **done** (the failed
documents list with a retry cap). Cron: **done** (scanner, extractor, rules and backup loops in the one process). Pub/sub,
event-driven architecture, distributed transactions, sagas: **NA** (one database). WebSockets, long polling, server-sent
events: **NA** (HTMX polling is enough). Webhooks: **NA** (they need a public address; Graph is polled every 5 minutes).

**6. Concurrency and consistency.** Race conditions: **done** (the 2026-11 fixes; guarded updates). Optimistic locking:
**done** (`version` columns, DEC-52). Pessimistic locking and deadlocks: **done** in the one form that applies (one process; the scanner and the
queue take SQLite's write lock up front with `BEGIN IMMEDIATE` and wait for it). Thread safety: **done** (the reader serves one document at a time; the one
uvicorn worker is a stated rule). Memory leaks: **L**, watched by the 24-hour soak at the PC. Clock skew: **NA** (the
server stamps every time). CAP, eventual consistency, distributed locks, garbage collection: **NA**.

**7. Observability and operations.** Logging: **done** (ids and counts only, never text; proved by a test). Monitoring and
alerts: **done** in the app (the health banner, in-app alerts, the stale-backup and stale-report banners); **L** for a
message to a phone (the app sends nothing, DEC-07). Metrics and latency, throughput, tail latency: **done** as counts in
the support bundle; **L** write a few SLOs after the soak. Distributed tracing, error budgets, P99: **NA**. Production
incidents and postmortems: **done** as the defect log and the support commands (status, bundle, logs, restart, rollback;
off until the client agrees in writing, A6). On-call: **NA** (the owner's own support from home, time-boxed).

**8. Security.** Secrets: **done** (read-only owner-only files, never in environment variables, logs or the database; a
hidden prompt at install). IAM: **done** (Exchange access limited to one mailbox and `Mail.Read` only; two roles in the
app; WSL's Windows account, C6, **N** at the PC). OAuth: **done** (app-only with a certificate for Microsoft; PKCE and
`state` for the Gmail test). JWT rotation: **NA** (server-side sessions). TLS and encryption in transit: **done** (HTTPS
over Tailscale; WireGuard under it). Encryption at rest: **N**, BitLocker on the PC (off today); restic backups are
encrypted. CSRF, SQL injection, XSS, SSRF: **done** and re-read in today's review; hostile files: **done** (the reader
container).

**9. Data lifecycle and versioning.** Migrations and schema versioning: **done** (a safety copy first; a newer database
is refused). Backups and disaster recovery: **done** and rehearsed on the Mac; the drill on the PC is **N**. API
versioning: **NA**. Semantic versioning: **N**, the tag `v0.1.0`. Dependency hell: **done** (lock file, upper bounds,
Dependabot, weekly scans, the base images pinned by digest), with no advisory accepted (2026-12-21).

**Standard practices (themes 10 to 14), changes since 2026-12-05.** Branch protection on `main` and Dependabot security
updates: **now on** (10.4). The release workflow waits for all four checks, and the base images are pinned by digest
(10.1, 10.2, 12.5; TC-OPS-17). A Chrome case for the report closing and tracking links, 80 of 80 in Chrome 159 (14.1).
The strongest-model security review: **done 2026-12-11** for the reader and the pilot's set-up, and
2026-12-19 for the cloud sign-in (14.4); the Cloudflare
security-audit skill named in the checklist was **not available in this environment** and was not run, so it stays **L**
for the production milestone (GL-7). Everything else in the 2026-12-05 table is unchanged.

**Low-hanging fruit done today (small, safe):** WSL's account and localhost fences in the scripts and the checklist; the
release gate; digest pins; a real interop check; DEF-058; the item-name rule for the open-PO report. **Asked, not done:**
removing the client's name and logo from the public repository (the owner kept them for now).

## Go-live refresh, 2026-12-28 (the pilot build; PB.3)

Written for the owner, the day the client asked for the pilot on their PC. The 2026-12-11 report above still stands for
all 111 topics; this section is only what changed since, and the short list for the visit. Nothing marked done here is
a promise about the PC itself: it has not been touched since the 12-11 visit.

**What changed since 2026-12-11.**
- **Backups trim again (DEF-068, fixed in PT-B.3.2, 2026-12-23).** The nightly `restic forget` never removed anything, so
  every night's copy would have been kept for ever; on the pilot that is the OneDrive folder filling up. It now keeps
  35 daily copies, proved against the real restic (TC-OPS-15). This matters for the pilot, not only the cloud.
- **Advisories.** The 12-11 line "none left" is **no longer true**: Pillow's GHSA-rr9w-vmjp-9cg9 has no fix yet and is
  accepted until **2027-01-20** (DEC-112, your decision, 2026-12-23), with the reason in `osv-scanner.toml`. pypdf is
  7.4.2 (GHSA-vxwm-8m4v-3m2w fixed). A newer Caddy is also due by 2027-01-20 (cloud only; the pilot has no Caddy).
- **The release is built from fresh layers (DEF-067, PB.1, 2026-12-28).** A release can no longer ship Debian packages
  older than the ones CI scanned.
- **The pilot's AI settings are fixed (PB.2, 2026-12-28):** Claude only, `claude-sonnet-5-5`, effort `medium`, a daily
  ceiling of 2,000,000 tokens, with no routing; the bake-off is not a gate for the pilot. The app refuses any other
  setting by name (TC-OPS-30). The client's own spending limit at the provider (A4) is the last stop.
- **The cloud package** (Track B, PT-B.1 to B.3.4) is built and tested but **not deployed and paused**; the Opus review
  (PT-B.3.5) and the Azure rehearsal (PT-B.4) wait until the pilot runs. It changes nothing in the pilot image's behaviour:
  it is off by default in the pilot profile.
- **Tests:** 2210 passed, 2 skipped on 2026-12-26; ruff and mypy clean; four required checks on every merge.

**Needed at the visit (the short list; unchanged items are in the 12-11 list above).**
1. **BitLocker on** and the recovery key kept by the client (C1; it was off).
2. **The Windows account for WSL** (C6) and Windows localhost forwarding off (C4).
3. **The three PowerShell scripts' first run** (never run anywhere), then the restart test (C5).
4. **Microsoft 365: B1 to B3** done by the client's administrator before `connect-graph`; the first call to the
   client's tenant has never been made. Plan B if it is not ready: a folder of `.eml` files, and connect the mailbox later.
5. **The client's own Anthropic key**, typed at the PC; their spending limit set and shown (A4).
6. **Tailscale's paid plan** (A7), seats counted.
7. **The restore drill** (E2), the backup password's printed copy with the client (E3), then the **24-hour soak** with a restart.
8. **The tag `v0.1.0`** and the install command's digest (PB.5): the release workflow's first real run.

**Known and accepted for the pilot.** DEF-059 (a huge-sheet test slow once on Linux), DEF-060 (a macOS reader test
failed once: the app said the reader had not passed its self-check) and DEF-061 (an admin's account actions are recorded with no address in the audit
trail) are open. DEF-061 is yours to decide; none blocks the pilot, but DEF-060 is worth watching at the PC, since it is about the reader's self-check.
A person still accepts every extracted document (DEC-08); the app sends no mail (DEC-07); no automatic acceptance.

**Topics whose verdict moved.** 9 Dependency hell: **done**, but with one accepted advisory (Pillow, to 2027-01-20).
3 Cost optimization: **done**, now with the model and ceiling fixed in writing. 9 Backups: **done**, and now trims
(DEF-068). Every other verdict is as on 2026-12-11.
