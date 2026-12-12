---
updated: 2026-12-12 11:30
by: Claude Code (Opus 5.5)
session: 2026-12-12-claude-build
---

# NOW — Etaxfiler payroll pipeline

**Branch:** `v0.1.x--feat/cleaning-validation` · **Last commit:** `v0.1.0-dev.3 - feat(ingest)` (the commit this file is saved in)
**Uncommitted:** nothing
**Docs synced through:** `v0.1.0-dev.3 - feat(ingest)` (2026-12-12) · **last full:** none

## Objective

Build the assessment in one session, 2026-12-12 11:00–17:00 EAT, block by block as PID Section 9 lists, and release
`v0.1.0` with the repository made public.

## In flight

Block 3 (cleaning and validation) is committed: `ingest/reader.py` (line numbers), `ingest/cleaning.py` (logged fixes),
`ingest/validation.py` (every reason), 87 new tests. Blocks 1–2 are merged into `v0.1.x` (PRs #1, #2). Ryan's
`.run/` edits ride in this commit, with `--cov` removed from the tests config (P-0001).

## Open threads

- Q-0001 — conflict count unit, asked by email on 2026-12-11; default in D-0003 until the answer arrives.
- D-0001 … D-0007 — proposed, approved in chat; waiting for Ryan's formal review.
- Handbook proposals (not made here): the `interviews\` folder area; port 8000 in the port register.

## Watch for

- P-0001 — the IDE test run exits 1 with every test passed: check the `.run/tests` arguments.

## Next step

Merge the ingest PR into `v0.1.x` (Ryan's yes), then branch `v0.1.x--feat/pipeline-storage` for PID Section 9, step 4.
