---
updated: 2026-12-12 12:38
by: Claude Code (Opus 5.5)
session: 2026-12-12-claude-build
---

# NOW — Etaxfiler payroll pipeline

**Branch:** `v0.1.x--chore/delivery` · **Last commit:** `v0.1.0-dev.8 - chore(delivery)` (the commit this file is saved in)
**Uncommitted:** nothing
**Docs synced through:** `v0.1.0-dev.8 - chore(delivery)` (2026-12-12) · **last full:** `v0.1.0-dev.8 - chore(delivery)` (2026-12-12)

## Objective

Release `v0.1.0`: the assessment is built; what is left is Ryan's "How I worked" note, the release and going public.

## In flight

Block 8 (delivery) is committed: Dockerfile, compose, runbook, full README with a placeholder "How I worked", full
docs-sync. Blocks 1–7 are merged (PRs #1–#7).

## Open threads

- README "How I worked" — Ryan writes it in his own words; it goes into the release commit.
- Q-0001 — conflict count unit, asked by email on 2026-12-11; default in D-0003 until the answer arrives.
- D-0003 note — a conflict held in one run is not remembered by later runs: Ryan to confirm.
- TUI — not built; Ryan to decide (time remains).
- `httpx2` for Starlette's test client: not added (Ryan did not choose); one deprecation warning remains.
- D-0001 … D-0007 — proposed, approved in chat; waiting for Ryan's formal review.
- Handbook proposals (not made here): the `interviews\` folder area; port 8000 in the port register.

## Watch for

- P-0001 — the IDE test run exits 1 with every test passed: check the `.run/tests` arguments.
- P-0002 — a full PIN in uvicorn's access log lines: `protect_access_log()` must stay in `create_app`.

## Next step

Merge the delivery PR into `v0.1.x`; Ryan's "How I worked" text into the README; release commit `v0.1.0 -
chore(release)` on `v0.1.x` (version files to 0.1.0, roadmap entry); release PR into `master`; tag `v0.1.0`; make the
repository public; send the link.
