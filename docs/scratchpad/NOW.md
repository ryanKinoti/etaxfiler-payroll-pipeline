---
updated: 2026-12-12 12:32
by: Claude Code (Opus 5.5)
session: 2026-12-12-claude-build
---

# NOW — Etaxfiler payroll pipeline

**Branch:** `v0.1.x--feat/cli-report` · **Last commit:** `v0.1.0-dev.7 - feat(cli)` (the commit this file is saved in)
**Uncommitted:** nothing
**Docs synced through:** `v0.1.0-dev.7 - feat(cli)` (2026-12-12) · **last full:** none

## Objective

Build the assessment in one session, 2026-12-12 11:00–17:00 EAT, block by block as PID Section 9 lists, and release
`v0.1.0` with the repository made public.

## In flight

Block 7 (CLI and report) is committed: `cli.py` commands, `report.py`, `GET /runs/{id}/report`, and the saved run in
`output/sample-run/`. Blocks 1–6 are merged (PRs #1–#6).

## Open threads

- Q-0001 — conflict count unit, asked by email on 2026-12-11; default in D-0003 until the answer arrives.
- D-0003 note — a conflict held in one run is not remembered by later runs: Ryan to confirm.
- `httpx2` for Starlette's test client: not added (Ryan did not choose); one deprecation warning remains.
- README "known limitations": one submit can take ~170 s in a single request; Retry-After dates are ignored; the mock
  gateway forgets keys on restart (D-0004 note); no authentication.
- D-0001 … D-0007 — proposed, approved in chat; waiting for Ryan's formal review.
- Handbook proposals (not made here): the `interviews\` folder area; port 8000 in the port register.

## Watch for

- P-0001 — the IDE test run exits 1 with every test passed: check the `.run/tests` arguments.
- P-0002 — a full PIN in uvicorn's access log lines: `protect_access_log()` must stay in `create_app`.

## Next step

Merge the CLI PR into `v0.1.x` (Ryan's yes), then branch `v0.1.x--chore/delivery` for PID Section 9, step 8: Dockerfile,
compose (API + gateway via `tools/serve_mock_gateway.py`), `infra/00-deployment-runbook.md`, the full README with
"How I worked" (Ryan's words), full docs-sync, release PR and tag `v0.1.0`, repository made public.
