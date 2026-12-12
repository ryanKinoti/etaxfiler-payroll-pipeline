---
document: Project Intelligence Document (PID)
template_version: 2.4.0
project: Etaxfiler payroll pipeline (assessment, Track B)
owner: Ryan Kinoti
trading_as: "—" # personal project
client: "—"
type: experiment # a time-boxed technical assessment for the Etaxfiler internship
annexes: []
status: active
confidentiality: public # private on GitHub while it is built, public at submission (D-0005)
repository: https://github.com/ryanKinoti/etaxfiler-payroll-pipeline
document_version: 0.1.11
created: 2026-12-12
last_updated: 2026-12-13
project_version: v0.1.0
---

# PID — Etaxfiler payroll pipeline (assessment, Track B)

> A living architectural thinking record: **what** was decided, **why**, and **where the project is going**.
> It is not a README or a technical spec. The rules agents must follow live in [AGENTS.md](AGENTS.md); this document
> holds the reasons behind them. Records: [decisions](docs/decisions/README.md) ·
> [questions](docs/questions/README.md) · [problems](docs/problems/README.md).

---

## 0. Read This First

**What it is:** a backend pipeline and API that cleans a messy payroll file, calculates monthly PAYE and files it
with a mock tax-authority gateway — my answer to the Etaxfiler internship assessment, Track B.

**Why it exists:** to show, in 6 focused hours, correct data handling, exact tax maths and safe integration that I
can explain and change live in a 45-minute interview.

**Phase:** released — `v0.1.0` (2026-12-13). All eight blocks were built on 2026-12-12 between 11:00 and 12:42 EAT,
then reviewed and fixed on 2026-12-13.

**In progress now:**

1. Submission: the repository made public and the link sent by email — [Section 9](#9-direction).

**Blocked by:** nothing. [Q-0001](docs/questions/0001-how-are-conflicts-counted.md) had no answer by submission; the
default in [D-0003](docs/decisions/0003-data-cleaning-and-duplicate-rules.md) stands.

**Hard deadline:** Sunday 2026-12-13 12:37 EAT (submission: a public GitHub link by email reply).

**Pick up from:** [NOW.md](docs/scratchpad/NOW.md) · [problems to watch](docs/problems/README.md)

### Reading guide

| If the task is… | Read |
| --- | --- |
| Any task, first session on this project | Section 0, then [AGENTS.md](AGENTS.md) |
| What the assessment asks, and how we read it | [docs/research/0001-assessment-analysis.md](docs/research/0001-assessment-analysis.md) |
| A new feature | Sections 1–2, 4, 5, and the decisions it touches |
| A technology or structural choice | Sections 3–4, 6, the Appendix, and the related records |
| A bug or an incident | Sections 4–5, 8, and [docs/problems/](docs/problems/README.md) |
| Planning the next steps | Sections 7–9 |
| Words you do not recognise | Section 10 |

> **DISCLAIMER NOTE:** entries marked like this flag areas where understanding is incomplete, provisional or subject
> to revision. They are not weaknesses; they keep the document truthful. Add them freely.

---

## 1. Purpose and Problem Statement

**The Problem:**

- Employers send payroll data to a tax-filing service, and the files are messy: stray spaces, lowercase PINs,
  amounts written as "KES 62,000", periods written three different ways, missing values and repeated rows.
- If that data is filed as it is, wrong tax is filed, or good rows are silently lost, and nobody can say which.
- Re-sending the same file, or retrying a failed filing, must never file anything twice.

**The Primary User(s):**

1. **Payroll operations analyst (Etaxfiler staff).** Loads an employer's file, reads what was fixed, rejected or held
   for review, and triggers the filing. Success: every row is accounted for, with a reason a person can act on.
2. **The assessment reviewer.** Clones the repository, runs it with a few exact commands, checks the counts and the
   tax figures against their own, and reads the code. Success: it starts first time and the numbers match.

**The Secondary User(s), if any:**

1. **The tax-authority gateway** (a mock here). Receives filed PAYE records in batches and answers with receipts,
   per-record rejections, or temporary refusals (503, 429).
2. **An operator deploying it on a server.** Runs it with Docker compose from the runbook.

**What success looks like:**

1. One run of the sample file reports: 64 read, 47 loaded, 11 rejected, 2 duplicates dropped, 4 conflicting rows
   (2 groups) — and every rejected or conflicting row has its file line number and reason.
2. PAYE matches the brief's four examples, and every band boundary, to the cent.
3. Running the same file twice changes nothing in the database and files nothing twice.
4. A gateway that answers 503 or 429 is retried with the same key, and every batch ends with a stored receipt.
5. The reviewer installs, runs and tests it with copy-paste commands from the README.

**What failure looks like:**

1. Counts that do not match the reviewer's, or a row that disappears without a reason.
2. A tax figure that is off by a cent (floating point, or rounding in the wrong place).
3. A retry that files a batch twice, or a gateway rejection that is lost.
4. A project that does not start on the reviewer's machine, or code I cannot explain line by line.

**Scope — and what this project is NOT:**

**In scope:**

1. Ingest, clean and validate the CSV; log every fix and every rejection.
2. Detect duplicates and conflicts; store clean rows; calculate PAYE.
3. An HTTP API for runs, exceptions and employee summaries.
4. Submission to the mock gateway with idempotency, retries and stored receipts.
5. Extras: a CLI, a Markdown data-quality report per run, Docker compose and a server runbook.

**Not in scope (and why):**

1. A web or mobile interface — the brief is backend only.
2. Real KRA rates or law — the brief fixes simplified rates; we use only those.
3. Authentication and multi-tenancy — not asked for; noted as a production gap in the README.
4. A live public deployment — reviewers run it locally; the runbook shows how a server would run it.
5. A TUI — cut unless the build is an hour ahead at the 5-hour mark.

---

## 2. Functional Requirements

**Pipeline**

1. **FR-01** `[core]` The system must read a payroll CSV and keep each row's file line number (header = line 1).
2. **FR-02** `[core]` The system must safely fix spaces, PIN case, "KES 62,000"-style amounts and the period formats
   "Aug 2026", "09/2026" and "2026-09", normalising periods to YYYY-MM, and log each fix.
3. **FR-03** `[core]` The system must reject a row with an invalid KRA PIN, an unusable gross salary or a period that
   is not a valid month of the tax year (2026), keeping the line number and every reason.
4. **FR-04** `[core]` The system must keep the first of identical repeats (same PIN, period and salary) and log the
   others as duplicates.
5. **FR-05** `[core]` The system must hold every row of a PIN-and-period group with different salaries in a conflict
   list for human review, loading none of them.
6. **FR-06** `[core]` The system must store clean rows so that a re-run of the same file creates no duplicates.
7. **FR-07** `[core]` The system must calculate NSSF, SHIF, housing levy, taxable pay, tax and PAYE for each clean row
   using only the brief's rules, kept in one config file.

**API**

8. **FR-08** `[core]` The system must let a user upload a file, or trigger a run on a file, through the API.
9. **FR-09** `[core]` `GET /runs/{id}` must return the counts: read, loaded, rejected, duplicates dropped, conflicts.
10. **FR-10** `[core]` `GET /runs/{id}/exceptions` must return every rejected or conflicting row with its line number
    and reason.
11. **FR-11** `[core]` `GET /employees/{pin}/summary` must return PAYE by month for that employee.

**Gateway submission**

12. **FR-12** `[core]` The system must POST clean PAYE records in batches to `/v1/returns/batch` with an
    `Idempotency-Key` header.
13. **FR-13** `[core]` The system must retry 503 and 429 answers with the same key, respect `Retry-After`, and stop
    after a set number of attempts.
14. **FR-14** `[core]` The system must store each batch's receipt and record every record the gateway rejects.

**Deliverables and extras**

15. **FR-15** `[core]` The repository must hold the saved output of one full run (counts and exceptions).
16. **FR-16** `[later]` A CLI must run the pipeline, submit, and show runs and exceptions.
17. **FR-17** `[later]` Each run must produce a short Markdown data-quality report.
18. **FR-18** `[later]` Docker compose must start the API and the mock gateway with one command.

> `[later]` here means "after the core works, within the same 6 hours" — the brief lists these as optional extras.

---

## 3. Non-Functional Requirements

**Performance Expectations:**

- A 64-row file runs in well under a second; submission time is dominated by the gateway's deliberate 503/429 answers.

**Concurrent Users:**

- One operator at a time. SQLite's single writer is enough.

**Availability and Uptime:**

- None: a local tool and API for an assessment.

**Data Sensitivity:**

- The sample data is made up (the brief says so). In production, KRA PINs and salaries are personal data under
  Kenya's Data Protection Act 2019: application logs must never print salaries or full PINs (a test guards it).
- The run records in the database (`run_exceptions`, `run_log`) do hold PINs and amounts: a reviewer needs them to
  act. In production they would sit behind authentication, like the records themselves.

**Security and Threat Model:**

1. Malformed or hostile CSV input → every field is validated on the server; parameterised SQL only.
2. Double filing through retries or re-runs → idempotency keys from batch content plus local submission state.
3. Oversized uploads → an upload size limit on the API.
4. No authentication — out of scope, written in the README as the first production gap.

**Data, Backups and Recovery:**

- The SQLite file is disposable and rebuilt from the input file; no backups.

**Budget Ceiling:**

- Zero: everything runs locally; GitHub Actions minutes on the free allowance.

**Scalability Horizon:**

- One file at a time. The layers (ingest → storage → gateway → API) would let PostgreSQL replace SQLite later.

**Platform and Device Constraints:**

- Must run on Windows, macOS and Linux with uv, and anywhere with Docker.

**Maintainability — the Solo-Maintainer Constraint:**

- Small modules (all under 300 lines, most under 200), one rule per function, no framework magic I cannot explain in the interview.

---

## 4. Architecture

**Tech Stack:**

| Layer | Technology (version) | Why | Confidence | Alternatives considered | Decision |
| --- | --- | --- | --- | --- | --- |
| Language | Python 3.13 | the brief allows Python or Node.js; `Decimal` is exact money maths in the standard library | high | Node.js (TypeScript) | [D-0001](docs/decisions/0001-use-python-fastapi-and-sqlite.md) |
| API | FastAPI 0.168 + uvicorn 0.56 | typed responses and a free `/docs` page reviewers can try | high | Flask, Django | [D-0001](docs/decisions/0001-use-python-fastapi-and-sqlite.md) |
| Database | SQLite via the built-in `sqlite3` | zero setup for reviewers; a unique key makes re-runs safe | high | PostgreSQL, SQLAlchemy | [D-0001](docs/decisions/0001-use-python-fastapi-and-sqlite.md) |
| HTTP client | httpx 0.29 | timeouts, and `MockTransport` to fake the gateway in tests | high | requests, urllib | [D-0001](docs/decisions/0001-use-python-fastapi-and-sqlite.md) |
| CLI | Typer 0.29 + Rich 15 | readable commands and tables in a few lines | medium | argparse, click | [D-0001](docs/decisions/0001-use-python-fastapi-and-sqlite.md) |
| Tests and checks | pytest 9.2, pytest-cov 7.1, ruff 0.17, mypy 2.4 | one command each; tabs set in ruff ([D-0006](docs/decisions/0006-indent-python-with-tabs.md)) | high | unittest, pyright | [D-0001](docs/decisions/0001-use-python-fastapi-and-sqlite.md) |
| Packaging | uv | one command installs Python and the locked dependencies | high | pip + venv, Poetry | [D-0001](docs/decisions/0001-use-python-fastapi-and-sqlite.md) |
| Delivery | Docker compose + runbook | "clone and run" and "run on a server" from one setup | high | a live cloud deploy | [D-0007](docs/decisions/0007-deliver-with-docker-compose-and-a-runbook.md) |

Versions are the latest on PyPI, checked 2026-12-11 (FastAPI 0.168.0 on 2026-12-12); `uv.lock` pins the exact ones.

**Why This Stack Was Chosen:**

- I leaned to Python + FastAPI + pytest before reading the brief, and use Python daily — that familiarity is a
  real reason here, because the interview asks me to change the code live.
- The brief's own constraints (exact decimals, a small data set, a reviewer who must run it) point the same way.

**Architecture Diagram:**

```text
CSV ─read─▶ raw rows (+line no.) ─clean─▶ normalised ─validate─┬─▶ REJECTED (line, reasons)
                                                                └─▶ valid ─dedupe─┬─▶ DUPLICATE (logged, dropped)
                                                                                  ├─▶ CONFLICT (all rows held)
                                                                                  └─▶ CLEAN ─tax─▶ SQLite (PIN+period)
                                                                                                     │
          mock gateway ◀── batches + Idempotency-Key, retry/backoff ── submit ◀─────────────────────┘
               └── receipt + per-record rejects ──▶ SQLite

API (FastAPI) and CLI (Typer) are two doors onto the same pipeline and submitter: no logic lives in either door.
```

**Project Structure:**

- How one run works: [docs/architecture/0001-pipeline.md](docs/architecture/0001-pipeline.md); how it is filed:
  [docs/architecture/0002-gateway-submission.md](docs/architecture/0002-gateway-submission.md).
- `src/payroll_pipeline/` holds the code in layers: `ingest/` (read, clean, validate, dedupe), `storage/`,
  `gateway/`, `api/`, plus `tax.py`, `rules.py`, `pipeline.py`, `report.py` and `cli.py`.
- `config/tax_rules.toml` holds every rate; `data/` and `tools/` hold the provided file and mock gateway, unchanged.
- New rules go in the layer that owns them, as one small function with its own test.

**Environments, Deployment and Secrets:**

- Local only, plus Docker compose for a server
  ([D-0007](docs/decisions/0007-deliver-with-docker-compose-and-a-runbook.md)).
- No secrets exist; settings come from environment variables listed in [.env.example](.env.example),
  read by `settings.py`.
- API on port 8000 (`API_PORT` overrides it); the mock gateway's port 8099 is fixed by the provided file.

**Known Limitations:**

- No authentication: anyone who can reach the API can use it (the runbook puts it behind HTTPS and a login).
- The mock gateway keeps its idempotency store in memory: restart it and old keys are forgotten. Our own submission
  records stop a resend of anything accepted; a batch whose answer was lost just before a restart could be filed
  again (D-0004 note).
- Filing runs inside the request: one submit can take about 170 s at worst. A background queue would be better.
- A `Retry-After` given as a date is ignored; SQLite has one writer at a time.
- The mock gateway binds to 127.0.0.1 only, which a separate Docker container cannot reach: compose runs it through
  `tools/serve_mock_gateway.py` on 0.0.0.0, with the provided file unchanged.

---

## 5. Quality

**Testing Strategy:**

- pytest, one command. Critical core: the tax calculation, the cleaning and validation rules, dedupe and re-run
  safety, and the retry/idempotency logic. Coverage floor 80%.
  Details: [docs/testing/README.md](docs/testing/README.md).

**Error Handling and Logging Conventions:**

- API errors share one shape: status code, error code, human message.
- Bad rows are data, not errors: they become exceptions with reasons and never stop a run.
- Application logs carry the run id and counts — never a salary or a full PIN. The run records in the database
  hold the row data a reviewer needs.

---

## 6. Decisions

| ID | Decision (one line) | Status | Date |
| --- | --- | --- | --- |
| [D-0001](docs/decisions/0001-use-python-fastapi-and-sqlite.md) | Python 3.13, FastAPI, built-in sqlite3, httpx, Typer, pytest, uv | proposed | 2026-12-12 |
| [D-0002](docs/decisions/0002-keep-tax-rules-in-toml-and-round-each-deduction.md) | Tax rules in TOML as strings; round each deduction, then PAYE once | proposed | 2026-12-12 |
| [D-0003](docs/decisions/0003-data-cleaning-and-duplicate-rules.md) | Cleaning, validation, duplicate and conflict rules, and how rows are counted | proposed | 2026-12-12 |
| [D-0004](docs/decisions/0004-submit-with-content-hash-keys-and-bounded-retries.md) | Submit as a separate step, content-hash keys, bounded retries | proposed | 2026-12-12 |
| [D-0005](docs/decisions/0005-run-this-assessment-on-a-lite-process.md) | Lite process, location, naming, versions and licence for this assessment | proposed | 2026-12-12 |
| [D-0006](docs/decisions/0006-indent-python-with-tabs.md) | Indent Python with tabs | proposed | 2026-12-12 |
| [D-0007](docs/decisions/0007-deliver-with-docker-compose-and-a-runbook.md) | Docker compose and a runbook, no live deploy; API port 8000 | proposed | 2026-12-12 |

I chose all seven while planning and building (2026-12-11 and 2026-12-12); they stay `proposed` until I review
them together.

---

## 7. Open Questions

| ID | Question (one line) | Why it matters | Blocks | Raised |
| --- | --- | --- | --- | --- |
| [Q-0001](docs/questions/0001-how-are-conflicts-counted.md) | Does "conflicts" count rows (4) or PIN-and-period groups (2)? | the reviewers compare our counts with theirs | nothing — default in D-0003 | 2026-12-11 |

---

## 8. Problems and Tensions

| ID | Problem (one line) | Severity | First noticed | Status |
| --- | --- | --- | --- | --- |
| none open | | | | |

**Severity scale:** 🔴 Blocking (prevents correct operation) | 🟡 Significant (creates meaningful friction or risk) | 🟢 Minor (annoying but manageable)

---

## 9. Direction

**Last updated:** 2026-12-13

**Milestones:**

1. Inception commit `v0.0.0` on `master` — 2026-12-12 11:00 EAT.
2. Release `v0.1.0` on `master`, tagged, and the repository made public — 2026-12-13.
3. Link sent by email reply — before 2026-12-13 12:37 EAT.

### Releases

| Version | Date | What it ships |
| --- | --- | --- |
| `v0.1.0` | 2026-12-13 | The whole assessment: cleaning and validation of the payroll CSV, duplicates and conflicts, exact PAYE from `config/tax_rules.toml`, SQLite storage with safe re-runs, the HTTP API, filing with the gateway (content-hash keys, safe retries, stored receipts), the CLI, a data-quality report, the saved sample run, Docker compose and a runbook; 275 tests, 100% coverage |

### Now (next 1–3 steps)

1. The repository made public, and the link sent by email reply.
2. Interview preparation: walk through the code from the CSV up, and rehearse small live changes.

### Next (steps 3–10)

3. My review of D-0001 … D-0007 together (each chosen during the build, still `proposed`).
4. Act on Etaxfiler's answer to Q-0001 if it arrives.

### Build log (planned box → actual, EAT, 2026-12-12)

Each block was one work branch off `v0.1.x`, merged by PR with a merge commit (D-0005).

| Block | Planned | Done | PR |
| --- | --- | --- | --- |
| 1 Scaffold | 11:00–11:30 | 11:08 | #1 |
| 2 Tax calculator (prover: not proven → fixed) | 11:30–12:15 | 11:22 | #2 |
| 3 Cleaning and validation | 12:15–13:15 | 11:31 | #3 |
| 4 Dedupe, storage, pipeline (prover: not proven → fixed) | 13:15–14:15 | 11:49 | #4 |
| 5 API | 14:15–15:00 | 11:57 | #5 |
| 6 Gateway submission (prover: not proven → fixed) | 15:00–16:00 | 12:22 | #6 |
| 7 CLI, report, saved sample run | 16:00–16:30 | 12:33 | #7 |
| 8 Docker, runbook, README, docs sync | 16:30–17:00 | 12:42 | #8 |
| Review fixes, "How I worked" note (2026-12-13) | — | 02:37 | #9 |

2026-12-13, release review: a clean-clone run of every README command (CLI, API, re-run, Docker) passed and found
six small issues; five were fixed in `v0.1.0-dev.9 - fix(output)`, and the sixth (compose builds the image twice)
was kept on purpose: sharing one image would need extra compose settings for a small saving.

### Later (horizon)

- A TUI (Textual) to browse runs and exceptions — not built; the CLI covers the brief's "script that shows runs and
  exceptions".
- Authentication, PostgreSQL, a submission queue that survives restarts — the README's "with more time" list.

---

## 10. Glossary

| Term | Meaning |
| --- | --- |
| Run | One pass of the pipeline over one file; has an id and counts |
| Line number | The row's physical line in the file, header = line 1 |
| Fix | A safe change made by cleaning (e.g. lowercase PIN → uppercase), logged |
| Rejected row | A row that fails validation; kept with every reason |
| Duplicate | A later row with the same PIN, period and salary as an earlier one; dropped and logged |
| Conflict | Every row of a PIN-and-period group whose salaries differ; held for human review |
| Clean row | A valid row that is neither a duplicate nor in conflict; stored and taxed |
| Batch | Up to N clean PAYE records sent in one gateway request |
| Idempotency key | A batch's fingerprint: the same records always produce the same key |
| Receipt | The gateway's `RCPT-…` id for a processed batch |
| PAYE | Pay As You Earn: monthly income tax after personal relief |

---

## Appendix: Architectural Decision Framework

> The checklist was walked for D-0001; its answers are in that record. The full checklist lives in the
> template I use for every PID and is not repeated here, to keep this assessment's PID short (D-0005).
