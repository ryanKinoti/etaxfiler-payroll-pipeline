---
id: 2026-12-13-claude-review
date: 2026-12-13
agent: Claude Code (Opus 5.5)
branch: v0.1.x--fix/review-findings
commits: ["v0.1.0-dev.9 - fix(output)"]
problems: [P-0002]
decisions: []
workstream: —
outcome: in-progress
---

# Session 2026-12-13 — review before submission

## Checkpoint

Written: 2026-12-13T01:55+03:00
Task and permission: Ryan's review mission (works, not convoluted, documented, understood from the CSV up); commits
only on his ask; push, PR, merge, release and going public each on his yes.
Done: briefing; Phase A clean-clone check (all README commands, re-run, API, Docker); five review fixes with tests,
saved in `v0.1.0-dev.9 - fix(output)` on `v0.1.x--fix/review-findings`
In flight / attempted / failed: a min-width rule for CLI table columns was tried and reverted (the table then
overflowed an 80-column terminal)
Uncommitted: none after the commit
Temporary files: the session scratchpad clean clone (cleanclone\), cleared at session end
Decided: Ryan runs the prover at the very end, before submission; compose keeps building the image twice
Proposed: none new
Open questions: Q-0001 (no reply by submission); where the brief PDFs are, for the line-by-line check
Lessons: Rich draws Unicode borders on a UTF-8 terminal; only our own text is guaranteed ASCII
Next step: Phase A's line-by-line check against the brief PDFs, then Phase B (simplicity audit)
Re-read first: docs/scratchpad/NOW.md, PID.md Section 0 and 9, README.md

## Goal

Before the deadline (2026-12-13 12:37 EAT): prove the build works end to end, is simple and documented, and that
Ryan can explain every part of it; then release and submit.

## What happened

1. 01:15 EAT — session briefing. Checks re-run: ruff, format, mypy clean; 268 passed, 100% coverage.
2. 01:25–01:40 — Phase A from a fresh GitHub clone of `v0.1.x`: install and all checks pass; the sample run gives
   64 = 47 + 11 + 2 + 4 and matches `output/sample-run/` except timestamps; a re-run inserts and files nothing; all
   9 endpoints and 9 error cases return the one error shape; the access log masks PINs; `docker compose` builds,
   is healthy and gives the same counts. Containers, volume and built images removed afterwards.
3. 01:40–01:50 — fixes, each test seen failing first and failing again when the fix was broken on purpose:
   - CLI tables wrap cells in a narrow terminal instead of cutting them short with an ellipsis (`make_table`).
   - The access log masks whatever sits in the PIN position of `/employees/...`, valid or not (P-0002 follow-up).
   - Stale lines in AGENTS.md, README (Q-0001 had no reply; 275 tests) and PID Section 9.
4. docs-sync quick: 8 docs checked; AGENTS.md, README.md, PID.md, P-0002 updated; the rest correct.
5. Saved in `v0.1.0-dev.9 - fix(output)`.
