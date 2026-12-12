# Etaxfiler payroll pipeline

My answer to the Etaxfiler Software Development Internship technical assessment, **Track B: Data & Integration**.

A backend that takes a messy payroll CSV and:

1. **cleans** what can be fixed safely, logging every fix, and **rejects** the rest with the file line and every reason;
2. separates **duplicates** (identical repeats, dropped and logged) from **conflicts** (same employee and month with
   different salaries, held for a person to review);
3. **stores** the clean rows in SQLite, so that running the same file again changes nothing;
4. calculates monthly **PAYE** with the assessment's simplified rules, exact to the cent;
5. exposes runs, exceptions and employee summaries through an **HTTP API** and a **command line**;
6. **files** the results with the provided mock tax gateway in batches, with idempotency keys and safe retries, so a
   record is never filed twice.

All data in this repository is made up, as the assessment states.

```text
CSV ─read─▶ rows (+file line) ─clean─▶ ─validate─┬─▶ REJECTED (line, every reason)
                                                  └─▶ valid ─dedupe─┬─▶ DUPLICATE (logged, dropped)
                                                                    ├─▶ CONFLICT  (all rows held)
                                                                    └─▶ CLEAN ─PAYE─▶ SQLite (one per PIN + month)
                                                                                          │
                 mock gateway ◀── batches + Idempotency-Key, same-key retries ── submit ◀─┘
                      └── receipt + per-record rejections ──▶ SQLite
```

## Results on the sample file

| Rows read | Loaded | Rejected | Duplicates dropped | Conflicts          |
| --------- | ------ | -------- | ------------------ | ------------------ |
| 64        | 47     | 11       | 2                  | 4 rows in 2 groups |

Every row is accounted for: 64 = 47 + 11 + 2 + 4. The saved output of one full run (counts, every exception with its
line and reason, the cleaning log, the gateway receipts and a report) is in [output/sample-run/](output/sample-run/README.md).

## Requirements

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (it installs Python 3.13 and the locked dependencies
  for you). Built and tested on Windows 11, and tested in CI on Ubuntu; the commands are the same on macOS.
- Docker, only for the compose option.

## Install and run

```bash
git clone https://github.com/ryanKinoti/etaxfiler-payroll-pipeline.git
cd etaxfiler-payroll-pipeline
uv sync
```

**1. Start the mock gateway** (the provided file, unchanged; it listens on 127.0.0.1:8099). Keep this terminal open.

```bash
uv run python tools/mock_gateway.py
```

**2a. Use the command line** (in a second terminal):

```bash
uv run payroll run data/payroll_sample.csv --submit   # process the file, then file it with the gateway
uv run payroll runs                                   # every run and its counts
uv run payroll exceptions 1                           # every rejected or conflicting row, with line and reasons
uv run payroll employee P126478448V                   # PAYE by month for one employee
uv run payroll report 1                               # the data-quality report (Markdown)
uv run payroll export 1 --to output/my-run            # save counts, exceptions, log, receipts and report as files
uv run payroll --help
```

**2b. Or use the HTTP API:**

```bash
uv run payroll serve          # http://127.0.0.1:8000 — interactive docs at http://127.0.0.1:8000/docs
```

| Method and path                 | What it does                                                                      |
| ------------------------------- | --------------------------------------------------------------------------------- |
| `POST /runs` (multipart `file`) | Upload a CSV and run the pipeline; returns the run and its counts (201)           |
| `GET /runs` · `GET /runs/{id}`  | Runs and their counts: rows read, loaded, rejected, duplicates dropped, conflicts |
| `GET /runs/{id}/exceptions`     | Every rejected or conflicting row, with its file line and reasons                 |
| `GET /runs/{id}/log`            | The cleaning fixes and the dropped duplicates                                     |
| `GET /runs/{id}/report`         | The data-quality report as Markdown                                               |
| `POST /runs/{id}/submit`        | File the run's records not yet accepted with the gateway                          |
| `GET /runs/{id}/submissions`    | Every batch sent: key, attempts, receipt, rejected records                        |
| `GET /employees/{pin}/summary`  | PAYE by month for one employee, and the total                                     |
| `GET /health`                   | Liveness                                                                          |

Errors always have one shape: `{"status": 404, "code": "run_not_found", "message": "No run with id 9."}`.
Money is always a string (`"15503.60"`), never a JSON number.

**3. Or run everything with Docker:**

```bash
docker compose up --build     # API on http://127.0.0.1:8000/docs, gateway on 127.0.0.1:8099
```

Running it on a server: [infra/00-deployment-runbook.md](infra/00-deployment-runbook.md).

Settings are environment variables with safe defaults, listed in [.env.example](.env.example) (database path, gateway
URL, batch size, retry limit, port). There are no secrets.

## Tests

```bash
uv run pytest                                                   # all tests
uv run pytest --cov=payroll_pipeline --cov-report=term-missing  # with coverage (the floor is 80%; it is 100%)
uv run ruff check . && uv run ruff format --check . && uv run mypy   # lint, format, types
```

- **275 tests**, one command, about 10 seconds. CI runs all of them on every pull request and on every push to
  `master` or a release line.
- **Tax**: the brief's four examples in every column, every band boundary and one cent either side, the caps, the
  floors and half-up rounding.
- **Cleaning and validation**: each rule alone and combined; the sample's exact 11 rejections and 5 fixes, by line.
- **Re-runs**: the same file twice inserts nothing; a later file with a different salary is a conflict, not an overwrite.
- **Gateway**: same key on every retry, `Retry-After`, the attempt limit, no retry on 4xx, rejections stored, and an
  end-to-end test against **the real provided gateway** (started on a free port) that meets its 503 and its 429.
- Every test was proven: the code was broken on purpose and the test had to fail. The tax, pipeline and gateway
  steps were also checked by a separate reviewing agent, whose findings were fixed (see the "How I worked" note).

## Design decisions

Each decision has a short record with the options considered: [docs/decisions/](docs/decisions/README.md).

| #                                                                                  | Decision                                                                                                   | Why                                                                                        |
| ---------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| [D-0001](docs/decisions/0001-use-python-fastapi-and-sqlite.md)                     | Python 3.13, FastAPI, SQLite through the built-in `sqlite3`, httpx, Typer, uv                              | `Decimal` for exact money, plain SQL with nothing hidden, one command to install           |
| [D-0002](docs/decisions/0002-keep-tax-rules-in-toml-and-round-each-deduction.md)   | Every rate in [config/tax_rules.toml](config/tax_rules.toml), written as strings                           | a rate changes without touching code; TOML numbers would load as floats                    |
| [D-0003](docs/decisions/0003-data-cleaning-and-duplicate-rules.md)                 | Fix only what is unambiguous; reject or hold everything else; never overwrite a stored salary              | "do not guess"; every row accounted for                                                    |
| [D-0004](docs/decisions/0004-submit-with-content-hash-keys-and-bounded-retries.md) | Idempotency key = sha256 of the batch's records; retry only 503/429/timeouts, same key, at most 5 attempts | the same records always carry the same key, so a resend is a replay, never a second filing |
| [D-0005](docs/decisions/0005-run-this-assessment-on-a-lite-process.md)             | A lighter version of my usual process                                                                      | fits the time box while keeping records, PRs and tests                                     |
| [D-0006](docs/decisions/0006-indent-python-with-tabs.md)                           | Tabs, enforced by `ruff format`                                                                            | my standard across projects                                                                |
| [D-0007](docs/decisions/0007-deliver-with-docker-compose-and-a-runbook.md)         | Docker compose and a runbook, no live deploy                                                               | a reviewer can run everything locally; a server needs one command                          |

How the pieces fit: [docs/architecture/0001-pipeline.md](docs/architecture/0001-pipeline.md) (one run) and
[docs/architecture/0002-gateway-submission.md](docs/architecture/0002-gateway-submission.md) (filing, and why
nothing is filed twice).

## Assumptions

The full list, with the reasoning, is in [docs/research/0001-assessment-analysis.md](docs/research/0001-assessment-analysis.md).

1. **Line numbers** are file lines, with the header as line 1 (what an editor shows).
2. **Conflicts are counted by row** (4 in the sample), with the number of groups (2) reported beside them. I asked
   Etaxfiler which they mean ([Q-0001](docs/questions/0001-how-are-conflicts-counted.md)); no answer came before
   submission, so this default stands.
3. **Rounding**: each deduction is rounded half up to the cent; taxable pay is gross minus the rounded deductions;
   the band tax is exact; PAYE is rounded once. This reproduces all four examples to the cent.
4. **Duplicates** compare the cleaned gross salary; other fields that differ are noted in the log. A group of
   identical repeats plus a different salary is a conflict as a whole.
5. **Accepted formats**: amounts with a `KES`/`Ksh` prefix and thousands commas; periods like `2026-09`, `09/2026`,
   `9/2026`, `Sep 2026`, `September 2026`. Anything else is rejected with a reason. Names keep their case.
6. **Gross salary** must be a plain number above zero with at most 2 decimal places.
7. **Line 32** (`2027-01`, paid 2026-08-28) looks like a typo for August, but is rejected: the brief says not to guess.
8. **Re-runs**: a record already stored with the same salary is "unchanged"; with a different salary it is a conflict
   and the stored record is kept. A conflict held in one run is not remembered: a later file that sends one salary
   loads it, as the employer's corrected answer.
9. **Filing** is a separate step, so a gateway outage never breaks ingestion. Batches of 10 (configurable): one sample
   run meets both the gateway's 503 and its 429.
10. **Retries**: 503, 429, timeouts and dropped connections, with the same key; `Retry-After` in seconds is obeyed
    (capped at 30 s), otherwise 0.5 s doubling to 8 s; at most 5 attempts. Other statuses stop at once.

## Known limitations

- **No authentication.** Anyone who can reach the API can use it. The runbook puts it behind HTTPS and a login.
- **The mock gateway forgets its keys when it restarts.** Our own records stop a resend of anything already accepted,
  but a batch whose answer was lost just before such a restart could be filed again.
- **Filing happens inside the request.** At worst one submit can take about 170 seconds (5 attempts × timeout and
  waits); a background queue would be better.
- A `Retry-After` given as a date is ignored (the backoff is used instead); the provided gateway sends seconds.
- **SQLite** has one writer at a time: fine for one operator, not for many.
- Starlette's test client prints one deprecation warning asking for `httpx2`; it does not affect the tests.

## What I would do with more time

1. Authentication per client, and a stated policy for who may see PINs and salaries.
2. A background worker that files batches and keeps retrying, with the API only queuing the work.
3. Ask the gateway owner how long keys are kept, and stop resending once that window has passed.
4. PostgreSQL behind the same storage layer, with migrations.
5. A way for a reviewer to resolve a conflict (choose the right salary) through the API, recorded with who and when.
6. Property-based tests for the tax bands, and a load test with a large payroll file.

## How I worked

**Time.** Planning on 2026-12-11, about 14:30–15:45 EAT: reading the brief, probing the sample file by hand,
sending my one question. Setting up the repository on 2026-12-12, 10:25–10:35. The build ran from the first commit
at 11:00 to the last block's merge at 12:42; the git history shows every step. On 2026-12-13 I reviewed it all
before releasing.

**AI.** Claude Code (Anthropic) wrote the code, the tests and most of the documents. I directed it with my own
agent skills and workflows: a written contract for each step, build then prove, and a record for every decision
and problem. It looked up current library documentation (Context7, official docs) rather than relying on memory.
Each block was its own branch and pull request, checked by GitHub Actions CI.

**What I decided.** The stack, the data rules (fix only what is unambiguous, never guess, hold conflicts for a
person), the rounding order, the question I sent Etaxfiler, and every commit and merge.

**How I checked the work.**

- I read each pull request's changes, and ran the tests, the API and the mock gateway myself in PyCharm.
- Every test was proven by breaking the code on purpose and watching it fail.
- A separate reviewing agent checked the three riskiest parts: the tax maths, the pipeline and the gateway. It said
  "not proven" each time and found real gaps, all fixed. The rounding rules were not fully tested. Repeats of a
  conflicting row were logged as duplicates. A batch that timed out could later be filed twice.
- Before release I ran every README command from a fresh clone, checked the build line by line against the brief,
  and fixed what that found. A CLI table hid data in a narrow terminal, and a malformed PIN reached the server log
  in full.

**What I caught.** During a live run I spotted full KRA PINs in the web server's access log. They are now masked
([P-0002](docs/problems/0002-access-log-printed-kra-pins.md)).

## Project records

[PID.md](PID.md) (the reasons) · [AGENTS.md](AGENTS.md) (the rules for anyone changing the code) ·
[docs/](docs/README.md) (decisions, questions, problems, architecture, testing, CI).
