---
updated: 2026-12-13 02:35
by: Claude Code (Opus 5.5)
session: 2026-12-13-claude-review
---

# NOW — Etaxfiler payroll pipeline

**Branch:** `v0.1.x--fix/review-findings` · **Last commit:** `v0.1.0-dev.10 - docs(records)` (the commit this file is saved in; not pushed)
**Uncommitted:** nothing
**Docs synced through:** `v0.1.0-dev.10 - docs(records)` (2026-12-13) · **last full:** `v0.1.0-dev.8 - chore(delivery)` (2026-12-12)

## Objective

Release `v0.1.0` and submit before Sunday 2026-12-13 12:37 EAT, with Ryan able to explain every part of it. Ryan's
review plan: A prove it works · B simplicity audit · C docs from a stranger's view · D release and submit ·
E deep understanding (walkthrough from the CSV up, interview prep).

## In flight

Phases A and B are done (session log items 2–7): every requirement and deliverable in the brief is met; the code is
not convoluted. On `v0.1.x--fix/review-findings`: the five review fixes (`v0.1.0-dev.9 - fix(output)`), then the
README "How I worked" note and the voice pass (`v0.1.0-dev.10 - docs(records)`): the public records speak in the
first person, with no private setup. 275 tests, 100% coverage. The branch is not pushed and has no PR yet; it
merges into `v0.1.x` before the release.

## Open threads

- Push `v0.1.x--fix/review-findings`, open its PR into `v0.1.x`, merge (each on Ryan's yes).
- Prover — Ryan runs it at the very end, before submission (his decision, 2026-12-13).
- PyCharm may hold old copies of the three `.run` configs (P-0001): if Edit Configurations does not show "Use SDK of
  module", reload them there.
- Q-0001 — no reply by submission; the D-0003 default stands (README and Q-0001 say so).
- D-0003 note — a conflict held in one run is not remembered by later runs: Ryan to confirm.
- TUI — not built; the agent recommends leaving it out (do less, do it well). Ryan to decide.
- `httpx2` for Starlette's test client: not added; one deprecation warning remains.
- D-0001 … D-0007 — proposed; waiting for Ryan's review of them together.
- Interview prep (questions and short answers) — kept outside the repository; not written yet (Phase E).
- Handbook proposals (not made here): the `interviews\` folder area; port 8000 in the port register.

## Watch for

- P-0001 — the IDE test run exits 1 with every test passed: check the `.run/tests` arguments.
- P-0002 — a full or malformed PIN in uvicorn's access log lines: `protect_access_log()` must stay in `create_app`.

## Next step

The release steps, each on Ryan's yes: push the fix branch, PR into `v0.1.x`, merge; release commit
`v0.1.0 - chore(release)` (full docs-sync first); prover; release PR `v0.1.x` → `master`; tag `v0.1.0`; make the
repository public; Ryan emails the link. Then Phase E (the walkthrough from the CSV up, interview prep).
