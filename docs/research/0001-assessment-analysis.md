# 0001 — Assessment analysis

[Etaxfiler payroll pipeline](../../README.md) › [Docs](../README.md) › **0001 Assessment analysis**

> Written 2026-12-11 with Claude Code, before any code. It paraphrases the two assessment PDFs
> (not committed, D-0005) and records what a probe of the sample file found.

## 1. The brief in short

- **Track B, backend only.** Python (FastAPI, Flask or Django) or Node.js; any database, SQLite or PostgreSQL easiest.
- **Time:** about 6–8 hours of focused work. **Deadline:** 48 hours after the email (2026-12-13 12:37 EAT).
- **Submission:** a public GitHub link by email reply. **Next step:** a 45-minute interview — walk through the
  solution and make one small change live.
- **Ground rules:** AI tools allowed, with a "How I worked" note; do less and do it well; write assumptions in the
  README; one question by email; no secrets, virtual environments or `node_modules` committed.

## 2. Requirements checklist

**Must have**

1. Ingest and clean the CSV: spaces, lowercase PINs, "KES 62,000" amounts, "Aug 2026" and "09/2026" periods;
   periods normalised to YYYY-MM.
2. Validate every row: KRA PIN (A or P, 9 digits, a capital letter); gross present, numeric, above 0; period a valid
   month in 2026. Keep each rejected row with its line number and a clear reason; drop nothing silently.
3. Duplicates (same PIN and period, identical values): keep the first, log the repeat. Different salaries: put all the
   rows in a conflict list for a human.
4. Store clean rows in a database; a re-run of the same file creates no duplicates.
5. PAYE for each clean row, rules in one config file or module.
6. API: upload or trigger a run · `GET /runs/{id}` (read, loaded, rejected, duplicates dropped, conflicts) ·
   `GET /runs/{id}/exceptions` · `GET /employees/{pin}/summary` (PAYE by month).
7. Gateway: batches to `/v1/returns/batch` with an `Idempotency-Key`; retry 503/429 with the same key, respect
   `Retry-After`, limit retries; store each receipt; record gateway-rejected records.
8. Tests: unit tests for the calculation and cleaning rules, and at least one test that runs the same file twice;
   all tests run with one command.
9. The output of one full run (counts and exceptions) saved in the repository.
10. README: install and run (exact commands, including the mock gateway), tests, design decisions, assumptions,
    what I would do with more time, "How I worked".

**Nice to have (the brief's extras)**

1. A data-quality report per run (HTML or Markdown).
2. A command-line way to run the pipeline, structured logging, or Docker.
3. A small page or script that shows runs and exceptions.

## 3. How it is scored (stated, no weights)

1. End-to-end functionality.
2. Correct calculation and data handling.
3. Code structure and clarity.
4. Tests.
5. Robustness and handling of edge cases.
6. README, assumptions and AI-use note.
7. Live walkthrough and a small change during the interview.

The assignment adds: do our counts match theirs; are bad rows explained and is a re-run safe; are retries and
idempotency correct; are the rules tested and the code easy to follow.

## 4. The tax rules (simplified, from the brief)

| Item | Rule (monthly, KES) |
| --- | --- |
| NSSF | 6% of gross, capped at 4,320 |
| SHIF | 2.75% of gross, minimum 300 |
| Housing levy | 1.5% of gross |
| Taxable pay | gross − NSSF − SHIF − housing levy, never below 0 |
| Bands | 10% on the first 24,000; 25% on the next 8,333; 30% on the next 467,667; 32.5% on the next 300,000; 35% above 800,000 |
| Relief | 2,400 off the tax; PAYE never below 0 |
| Rounding | decimals, half up to the cent, for PAYE and each deduction |

The brief's four examples (gross 20,000 / 30,000 / 85,000 / 1,000,000 → PAYE 0.00 / 731.25 / 15,503.60 /
293,496.35) were reproduced to the cent by a probe using D-0002's calculation order.

## 5. What the sample file holds (probe, 2026-12-11)

64 data rows, 7 columns, CRLF line endings, one quoted field with a comma (`"KES 62,000"`).

| Outcome | Count | File lines (header = 1) |
| --- | --- | --- |
| Read | 64 | 2–65 |
| Rejected — PIN | 4 | 4 (`A12345678`), 24 (`B1234567890C`), 37 (`12345678901`), 46 (blank) |
| Rejected — gross | 4 | 7 (−45000), 27 (blank), 40 (`abc`), 54 (`0`) |
| Rejected — period | 3 | 10 (`2026-13`), 32 (`2027-01`), 49 (blank) |
| Duplicates dropped | 2 | 62 repeats 22 · 63 repeats 35 |
| Conflicts | 4 rows, 2 groups | 42 vs 64 (85,000 / 93,500) · 52 vs 65 (35,000 / 38,500) |
| Loaded | 47 | 47 + 11 + 2 + 4 = 64 |

Fixed rather than rejected: 5 (`Aug 2026`), 6 (`KES 62,000`), 9 (lowercase PIN), 12 (spaces round the PIN),
18 (`09/2026`). Left alone: 15 (`MERCY ACHIENG` — harmless). Line 32 looks like a typo for 2026-08 (paid
2026-08-28) but is rejected: the brief says not to guess.

## 6. The mock gateway's behaviour

1. Missing `Idempotency-Key` → 400; empty or missing `records` → 422; bad JSON → 400.
2. A known key → the stored answer again, with `X-Idempotent-Replay: true` — **even if the body differs**.
3. On the first attempt of a new key: every 3rd new key → 503; every 5th → 429 with `Retry-After: 1`; the 15th is a
   503. The retry with the same key succeeds.
4. Per-record checks (PIN, `YYYY-MM` period, PAYE numeric and ≥ 0); rejections come back by index.
5. State is in memory: a restart forgets every key and receipt. It binds 127.0.0.1:8099 only.

## 7. Ambiguities and the assumption taken

| # | Ambiguity | Assumption | Record |
| --- | --- | --- | --- |
| 1 | Conflicts counted by row (4) or group (2)? | Rows, with groups reported beside them | Q-0001, D-0003 |
| 2 | Line number base | Physical file line, header = 1 | D-0003 |
| 3 | What "identical values" compares | The cleaned gross; other differing fields are noted | D-0003 |
| 4 | A row with several problems | Every reason listed | D-0003 |
| 5 | Order of checks | Clean → validate → dedupe | D-0003 |
| 6 | Three or more rows, mixed | The whole group is a conflict | D-0003 |
| 7 | Re-running the same file | One record per (PIN, period), never written twice; reported as unchanged | D-0003 |
| 8 | A later file changes a stored salary | A conflict, never an overwrite | D-0003 |
| 9 | Gross with more than 2 decimals | Rejected | D-0003 |
| 10 | Accepted formats | The brief's plus close variants (`Ksh`, `August 2026`, `9/2026`) | D-0003 |
| 11 | Name and department | Trimmed only, case kept | D-0003 |
| 12 | Batch size | 10, configurable | D-0004 |
| 13 | Idempotency key | sha256 of the batch's canonical JSON | D-0004 |
| 14 | What is retried | 503, 429, timeouts, connection errors; max 5 attempts | D-0004 |
| 15 | When to submit | A separate step | D-0004 |
| 16 | Duplicates in `/exceptions` | No: exceptions are rejected and conflicting rows; duplicates are in the run log and report | D-0003 |
| 17 | The tax year | 2026, a config value | D-0002 |
| 18 | Rounding order | Deductions rounded first; PAYE rounded once | D-0002 |
