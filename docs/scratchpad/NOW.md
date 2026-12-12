---
updated: 2026-12-12 11:15
by: Claude Code (Opus 5.5)
session: 2026-12-12-claude-build
---

# NOW — Etaxfiler payroll pipeline

**Branch:** `v0.1.x--feat/tax-calculator` · **Last commit:** `v0.1.0-dev.2 - feat(tax)` (the commit this file is saved in)
**Uncommitted:** nothing
**Docs synced through:** `v0.1.0-dev.2 - feat(tax)` (2026-12-12) · **last full:** none

## Objective

Build the assessment in one session, 2026-12-12 11:00–17:00 EAT, block by block as PID Section 9 lists, and release
`v0.1.0` with the repository made public.

## In flight

Block 2 (tax calculator) is committed: `config/tax_rules.toml`, `rules.py` (strict loader), `tax.py` (pure
calculation), 46 new tests; the prover's four findings closed. Block 1 (scaffold) is merged into `v0.1.x` (PR #1).
The tax branch's draft PR follows the first push.

## Open threads

- Q-0001 — conflict count unit, asked by email on 2026-12-11; default in D-0003 until the answer arrives.
- D-0001 … D-0007 — proposed, approved in chat; waiting for Ryan's formal review.
- Handbook proposals (not made here): the `interviews\` folder area; port 8000 in the port register.

## Watch for

- nothing yet

## Next step

Merge the tax PR into `v0.1.x` (Ryan's yes), then branch `v0.1.x--feat/cleaning-validation` for PID Section 9, step 3.
