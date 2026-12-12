---
updated: 2026-12-13 01:55
by: Claude Code (Opus 5.5)
session: 2026-12-13-claude-review
---

# NOW — Etaxfiler payroll pipeline

**Branch:** `v0.1.x--fix/review-findings` · **Last commit:** `v0.1.0-dev.9 - fix(output)` (the commit this file is saved in; not pushed)
**Uncommitted:** nothing
**Docs synced through:** `v0.1.0-dev.9 - fix(output)` (2026-12-13) · **last full:** `v0.1.0-dev.8 - chore(delivery)` (2026-12-12)

## Objective

Release `v0.1.0` and submit before Sunday 2026-12-13 12:37 EAT, with Ryan able to explain every part of it. Ryan's
review plan: A prove it works · B simplicity audit · C docs from a stranger's view · D release and submit ·
E deep understanding (walkthrough from the CSV up, interview prep).

## In flight

Phase A is done except the line-by-line check against the brief PDFs (Ryan to give their path). The five review
fixes are committed on `v0.1.x--fix/review-findings`: 275 tests, 100% coverage. The branch is not pushed and has no
PR yet; it merges into `v0.1.x` before the release.

## Open threads

- The brief PDFs' location — needed for the line-by-line check (they are not under `D:\programming\interviews`).
- Push `v0.1.x--fix/review-findings`, open its PR into `v0.1.x`, merge (each on Ryan's yes).
- Prover — Ryan runs it at the very end, before submission (his decision, 2026-12-13).
- README "How I worked" — a marked placeholder; Ryan writes it in his own words (or drafts it with the agent).
- Q-0001 — no reply by submission; the D-0003 default stands (README says so).
- D-0003 note — a conflict held in one run is not remembered by later runs: Ryan to confirm.
- TUI — not built; the agent recommends leaving it out (do less, do it well). Ryan to decide.
- `httpx2` for Starlette's test client: not added; one deprecation warning remains.
- D-0001 … D-0007 — proposed, approved in chat; waiting for Ryan's formal review (`review-queue`).
- Interview prep (questions and short answers) — in `D:\programming\interviews\_private\etaxfiler\` (outside the
  repo; empty so far).
- Handbook proposals (not made here): the `interviews\` folder area; port 8000 in the port register.

## Watch for

- P-0001 — the IDE test run exits 1 with every test passed: check the `.run/tests` arguments.
- P-0002 — a full or malformed PIN in uvicorn's access log lines: `protect_access_log()` must stay in `create_app`.

## Next step

Phase A's line-by-line check against the brief (once Ryan gives the PDFs' path), then Phase B: a read-only simplicity
audit of the source, findings reported and fixed only on Ryan's yes. Then the release steps, each on his yes: merge
the fix branch; "How I worked" into the README; release commit `v0.1.0 - chore(release)`; prover; release PR
`v0.1.x` → `master`; tag `v0.1.0`; make the repository public; Ryan emails the link.
