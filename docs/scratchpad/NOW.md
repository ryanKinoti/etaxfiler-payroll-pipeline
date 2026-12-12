---
updated: 2026-12-12 11:58
by: Claude Code (Opus 5.5)
session: 2026-12-12-claude-build
---

# NOW — Etaxfiler payroll pipeline

**Branch:** `v0.1.x--feat/api` · **Last commit:** `v0.1.0-dev.5 - feat(api)` (the commit this file is saved in)
**Uncommitted:** nothing
**Docs synced through:** `v0.1.0-dev.5 - feat(api)` (2026-12-12) · **last full:** none

## Objective

Build the assessment in one session, 2026-12-12 11:00–17:00 EAT, block by block as PID Section 9 lists, and release
`v0.1.0` with the repository made public.

## In flight

Block 5 (API) is committed: `api/` (app, routers, schemas, one error shape, PIN-masking access log), `payroll serve`,
`.run/api`. Blocks 1–4 are merged into `v0.1.x` (PRs #1–#4).

## Open threads

- Q-0001 — conflict count unit, asked by email on 2026-12-11; default in D-0003 until the answer arrives.
- D-0003 note — a conflict held in one run is not remembered by later runs: Ryan to confirm.
- Starlette 1.10 warns its test client prefers `httpx2` (pydantic/httpx2): add it as a dev dependency? Ryan to decide.
- D-0001 … D-0007 — proposed, approved in chat; waiting for Ryan's formal review.
- Handbook proposals (not made here): the `interviews\` folder area; port 8000 in the port register.

## Watch for

- P-0001 — the IDE test run exits 1 with every test passed: check the `.run/tests` arguments.
- P-0002 — a full PIN in uvicorn's access log lines: `protect_access_log()` must stay in `create_app`.

## Next step

Merge the API PR into `v0.1.x` (Ryan's yes), then branch `v0.1.x--feat/gateway-submission` for PID Section 9, step 6.
