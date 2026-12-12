# Etaxfiler payroll pipeline — agent rules

<!--
  The project's rulebook for every agent. Rules here; reasons in the PID. About 120 lines, under 8 KB.
  Last synced with the PID: 2026-12-13 (PID document_version 0.1.9).
-->

## Project identity

| Field      | Value |
| ---------- | ----- |
| Kind       | personal (a technical assessment for the Etaxfiler internship, Track B) |
| Owner      | Ryan Kinoti |
| Trading as | Ryan (personal project) |
| Client     | — |
| Built on   | — |
| Serves     | — |
| Shipping   | — |
| Local path | `interviews\etaxfiler` (outside the handbook's table, D-0005) |
| GitHub     | `ryanKinoti/etaxfiler-payroll-pipeline` (private · public at submission) |
| Deployment | none yet · Docker compose + `infra/00-deployment-runbook.md`, no live deploy (D-0007) |
| Distribution | release only |

**What it is:** a backend that cleans a messy payroll CSV, calculates PAYE with the brief's rules, exposes runs and
exceptions through an API and files the results with a mock gateway. **Status:** active (built 2026-12-12).

## Start here

1. `PID.md` Section 0, then Section 9 (the block-by-block plan with times).
2. `docs/scratchpad/NOW.md`, then `docs/problems/README.md` ("Watch for").
3. What the brief asks and how we read it: `docs/research/0001-assessment-analysis.md`.

**Needs:** uv (it installs Python 3.13 from `.python-version`); Docker only for compose.
**Variables:** names and meanings in `.env.example` (no secrets exist in this project).

## Stack

| Layer | Technology and version | Decision |
| --- | --- | --- |
| Language | Python 3.13, `Decimal` for all money | D-0001, D-0002 |
| API | FastAPI 0.168 + uvicorn 0.56 (+ python-multipart for uploads) | D-0001 |
| Database | SQLite through the built-in `sqlite3`, plain SQL | D-0001 |
| Gateway client | httpx 0.29 (`MockTransport` in tests) | D-0001, D-0004 |
| CLI | Typer 0.29 + Rich 15 | D-0001 |
| Checks | ruff 0.17 (tabs), mypy 2.4, pytest 9.2 + pytest-cov 7.1 | D-0001, D-0006 |

## Commands

| Task | Command |
| --- | --- |
| Install | `uv sync` |
| Run the mock gateway | `uv run python tools/mock_gateway.py` (127.0.0.1:8099, fixed); elsewhere: `uv run python tools/serve_mock_gateway.py --host 0.0.0.0 --port 8099` |
| Run the API | `uv run payroll serve` (port 8000; `API_PORT` overrides); docs at `/docs` |
| Run the pipeline | `uv run payroll run data/payroll_sample.csv --submit` (then `payroll runs`, `exceptions 1`, `report 1`) |
| Save a run's output | `uv run payroll export 1 --to output/sample-run` |
| Lint | `uv run ruff check .` |
| Format check | `uv run ruff format --check .` |
| Type check | `uv run mypy` |
| Test (all) | `uv run pytest` (in PyCharm: the shared `.run/` configs **tests**, **api**, **mock gateway**) |
| Test (one file) | `uv run pytest tests/unit/test_tax.py` |
| Coverage | `uv run pytest --cov=payroll_pipeline --cov-report=term-missing` |
| Compose | `docker compose up --build` |

Commit checks: lint, format check, type check, test — all must pass.

Versions: one number in `pyproject.toml` and the PID `project_version`, `vX.Y.Z-dev.N` toward the next release
(`versioning`); PEP 440 spells `v0.1.0-dev.3` as `0.1.0.dev3` in `pyproject.toml`.
Branches: stable master · line v0.1.x · work v0.1.x--<type>/<what> · merged by PR with a merge commit (`git-branch`).

## Rules

**Tax and money**

- Every rate, band, cap and the tax year live in `config/tax_rules.toml`, written as strings; code never holds a
  rate. (D-0002)
- Money is `Decimal` end to end and a string in JSON; never `float()`. (D-0002)
- Round each deduction half up to the cent; taxable pay = gross − rounded deductions; round PAYE once. (D-0002)

**Data**

- Order is read → clean → validate → dedupe; a rejected row is never a duplicate or a conflict. (D-0003)
- Each cleaning fix and each validation rule is one small named function with its own test. (D-0003)
- Never guess a value: an ambiguous row is rejected or held as a conflict, with its line number and every reason.
  (D-0003)
- Line numbers are physical file lines, header = line 1. (D-0003)
- Counts always reconcile: read = loaded + rejected + duplicates + conflict rows. (D-0003)

**Gateway**

- The idempotency key is the sha256 of the batch's canonical JSON; a retry reuses it. (D-0004)
- Retry only 503, 429, timeouts and connection errors, at most 5 attempts, honouring `Retry-After`. (D-0004)
- Never resend a record the gateway has accepted; store every receipt and every per-record rejection. (D-0004)

**Code**

- The API and the CLI only parse input, call the pipeline or submitter, and format output. (D-0001)
- `tools/mock_gateway.py` and `data/payroll_sample.csv` are the provided files: never edit them. (D-0005)
- Application logs carry the run id and counts — never a salary or a full KRA PIN; a test guards it. (PID Section 3)
- The uvicorn access log masks whatever sits in the PIN position of `/employees/...`, valid or not, and any
  PIN-shaped text; keep `protect_access_log()` in `create_app`. (P-0002)
- Our own CLI text and the report are plain ASCII: a Windows console (cp1252) cannot print arrows or dashes. Rich
  draws table borders itself (Unicode on a UTF-8 terminal, ASCII otherwise). CLI tables come from `make_table`, so a
  cell wraps in a narrow terminal and is never cut short.

## Boundaries

- **Always:** run the commit checks; keep the counts test green; update `docs/scratchpad/NOW.md` at each block end.
- **Ask first:** changing a rule in D-0002 or D-0003; changing the batch size or retry policy; pushing, merging, making
  the repository public.
- **Never:** commit the assessment PDFs, private notes or a `.env`; rewrite commit timestamps or history (D-0005).

## Gotchas

- The mock gateway binds 127.0.0.1:8099 only; another Docker container cannot reach it without the compose workaround.
  (D-0007)
- The mock gateway forgets idempotency keys when restarted; our submission records are the real guard. (D-0004)
- A plain TOML number loads as a float: keep rates as strings. (D-0002)
- Ruff must not lint `tools/mock_gateway.py` (provided code, dense style). (D-0005)
- PyCharm's runner exits 1 if a run config passes `--cov`; IDE coverage uses "Run with Coverage". After editing
  a `.run/` file outside the IDE, reload it there. Count `testFailed` in the IDE log, not the exit code. (P-0001)
