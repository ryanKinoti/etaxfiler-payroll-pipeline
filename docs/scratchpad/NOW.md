---
updated: 2026-12-12 11:47
by: Claude Code (Opus 5.5)
session: 2026-12-12-claude-build
---

# NOW — Etaxfiler payroll pipeline

**Branch:** `v0.1.x--feat/pipeline-storage` · **Last commit:** `v0.1.0-dev.4 - feat(pipeline)` (the commit this file is saved in)
**Uncommitted:** nothing
**Docs synced through:** `v0.1.0-dev.4 - feat(pipeline)` (2026-12-12) · **last full:** none

## Objective

Build the assessment in one session, 2026-12-12 11:00–17:00 EAT, block by block as PID Section 9 lists, and release
`v0.1.0` with the repository made public.

## In flight

Block 4 (pipeline and storage) is committed: `ingest/dedupe.py`, `storage/` (schema, connection, queries),
`pipeline.py` (one transaction, reconciling counts, safe re-runs). The prover's findings F1 and F2 are fixed and
tested. Blocks 1–3 are merged into `v0.1.x` (PRs #1–#3).

## Open threads

- Q-0001 — conflict count unit, asked by email on 2026-12-11; default in D-0003 until the answer arrives.
- D-0003 note — a conflict held in one run is not remembered by later runs: Ryan to confirm.
- D-0001 … D-0007 — proposed, approved in chat; waiting for Ryan's formal review.
- Handbook proposals (not made here): the `interviews\` folder area; port 8000 in the port register.

## Watch for

- P-0001 — the IDE test run exits 1 with every test passed: check the `.run/tests` arguments.

## Next step

Merge the pipeline PR into `v0.1.x` (Ryan's yes), then branch `v0.1.x--feat/api` for PID Section 9, step 5.
