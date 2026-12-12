---
updated: 2026-12-13 02:55
by: Claude Code (Opus 5.5)
session: 2026-12-13-claude-review
---

# NOW — Etaxfiler payroll pipeline

**Branch:** `v0.1.x` · **Last commit:** `v0.1.0 - chore(release)` (the commit this file is saved in; not pushed)
**Uncommitted:** nothing
**Docs synced through:** `v0.1.0 - chore(release)` (2026-12-13) · **last full:** `v0.1.0 - chore(release)` (2026-12-13)

## Objective

Release `v0.1.0` and submit before Sunday 2026-12-13 12:37 EAT, with Ryan able to explain every part of it. Ryan's
review plan: A prove it works · B simplicity audit · C docs from a stranger's view · D release and submit ·
E deep understanding (walkthrough from the CSV up, interview prep).

## In flight

Phases A to C are done (session log). PR #9 (review fixes, "How I worked" note, voice pass) is merged into `v0.1.x`.
The release commit sets every version to `0.1.0`, records the release in PID Section 9 and carries the full
docs-sync; it is on `v0.1.x`, not pushed. 275 tests, 100% coverage.

## Open threads

- Prover — Ryan runs it on the release commit before submission (his decision, 2026-12-13).
- Push `v0.1.x`, release PR `v0.1.x` → `master`, merge, tag `v0.1.0`, make the repository public (each on Ryan's yes).
- PyCharm may hold old copies of the three `.run` configs (P-0001): if Edit Configurations does not show "Use SDK of
  module", reload them there.
- Q-0001 — no reply by submission; the D-0003 default stands (README and Q-0001 say so).
- D-0003 note — a conflict held in one run is not remembered by later runs: Ryan to confirm.
- TUI — not built; the agent recommends leaving it out (do less, do it well). Ryan to decide.
- `httpx2` for Starlette's test client: not added; one deprecation warning remains.
- D-0001 … D-0007 — proposed; waiting for Ryan's review of them together.
- Interview prep (questions and short answers) — kept outside the repository; not written yet (Phase E).
- Handbook proposals (not made here): the `interviews\` folder area; port 8000 in the port register.
- `tests/fixtures/` exists as an empty, untracked folder on Ryan's disk only.

## Watch for

- P-0001 — the IDE test run exits 1 with every test passed: check the `.run/tests` arguments.
- P-0002 — a full or malformed PIN in uvicorn's access log lines: `protect_access_log()` must stay in `create_app`.

## Next step

Ryan's prover run on `v0.1.0 - chore(release)`. Then, each on his yes: push `v0.1.x`; the release PR into `master`;
merge; tag `v0.1.0` and push it; make the repository public; Ryan emails the link. Then Phase E (the walkthrough
from the CSV up, interview prep).
