---
id: 2026-12-12-claude-build
date: 2026-12-12
agent: Claude Code (Opus 5.5)
branch: master, v0.1.x and its work branches
commits: ["v0.0.0 - docs(inception)", "v0.1.0-dev.1 - chore(scaffold)", "v0.1.0-dev.2 - feat(tax)", "v0.1.0-dev.3 - feat(ingest)", "v0.1.0-dev.4 - feat(pipeline)", "v0.1.0-dev.5 - feat(api)", "v0.1.0-dev.6 - feat(gateway)", "v0.1.0-dev.7 - feat(cli)", "v0.1.0-dev.8 - chore(delivery)"]
problems: [P-0001, P-0002]
decisions: [D-0001, D-0002, D-0003, D-0004, D-0005, D-0006, D-0007]
workstream: —
outcome: partly-done
---

# Session 2026-12-12 — plan and build the assessment

## Checkpoint

Written: 2026-12-12T12:44+03:00
Task and permission: plan, set up and build the Track B assessment; commits, pushes, PRs and merges only on Ryan's
yes for each step. Ryan closed the session to review everything in a new one.
Done: blocks 1-8 merged into v0.1.x by PRs #1-#8 (CI green); 268 tests, 100% coverage; full docs-sync.
In flight / attempted / failed: none
Uncommitted: NOW.md and this log (the hand-over)
Temporary files: the session scratchpad (probe, smoke and prover files), cleared at session end
Decided: stack, rules, lite process, tabs, location, GitHub name, port 8000, no licence, T0 = 11:00, ask at each step
Proposed: D-0001...D-0007 await formal review; D-0003 conflict-memory note; TUI left out
Open questions: Q-0001 (asked by email)
Lessons: P-0001, P-0002; the prover found real gaps in all three critical blocks
Next step: Ryan's review, then the How I worked note and the release (NOW.md)
Re-read first: docs/scratchpad/NOW.md, PID.md Section 0 and 9, README.md

## Goal

Answer the Etaxfiler Track B assessment with a small, tested, explainable backend, planned in full before the first
commit, and built in about 6 hours from it.

## What happened

1. 2026-12-11, about 14:30–15:45 EAT — read both PDFs, the sample file and the mock gateway; probed the file and the
   tax examples with a throwaway script; wrote the requirements, ambiguities and the one question (sent by Ryan).
2. 2026-12-11 — Ryan chose: lite process, tabs, repo root `interviews\etaxfiler`, public-ready from the start.
3. 2026-12-12 10:25–10:35 EAT — created the private GitHub repo; wrote the PID, decisions, question, AGENTS.md,
   README skeleton, docs front door, feature map and this log.
4. 2026-12-12 11:00 EAT — inception commit `v0.0.0 - docs(inception)` on `master` (T0).
5. 2026-12-12 11:01 EAT — Ryan pushed `master`; line `v0.1.x` created and pushed; branch `v0.1.x--chore/scaffold`.
6. 2026-12-12 11:05 EAT — scaffold built and checked (ruff, mypy, 10 tests, 100% coverage; a deliberate break caught),
   saved in `v0.1.0-dev.1 - chore(scaffold)`.
7. 2026-12-12 11:11 EAT — PR #1 merged into `v0.1.x` with a merge commit (CI green); branch `v0.1.x--feat/tax-calculator`.
8. 2026-12-12 11:14 EAT — tax rules and calculator built: 52 tests, 99% coverage; five deliberate breaks all caught.
9. 2026-12-12 11:20 EAT — prover verdict "not proven": the code matched a 32,449-value reference, but the tests did not
   guard "taxable = gross - rounded deductions", PAYE half-up, `tax_year = true` or a non-table band. Four tests
   added, each catching its break; docstring fixed. 56 tests, 100% coverage. Prover not re-run.
   Saved in `v0.1.0-dev.2 - feat(tax)`.
10. 2026-12-12 11:25 EAT — PR #2 merged into `v0.1.x` (CI green); branch `v0.1.x--feat/cleaning-validation`.
11. 2026-12-12 11:29 EAT — reader, cleaning and validation built: 143 tests, 100% coverage. The sample gives exactly the
    11 rejections and 5 fixes of the hand analysis. Tests caught a real bug ("KSHS" matched as "KSH"); one break
    ("any first PIN letter") was missed until a test was added; all 11 breaks now caught. P-0001 logged (PyCharm
    runner and `--cov`). Saved in `v0.1.0-dev.3 - feat(ingest)`.
12. 2026-12-12 11:33 EAT — PR #3 merged into `v0.1.x` (CI green); branch `v0.1.x--feat/pipeline-storage`.
13. 2026-12-12 11:36 EAT — dedupe, SQLite storage and the pipeline built: the sample gives 64 / 47 / 11 / 2 / 4 (2 groups),
    the second run 0 inserted / 47 unchanged; 162 tests, 100% coverage; eight deliberate breaks all caught; the wheel
    carries `schema.sql`. Prover pass started in the background.
14. 2026-12-12 11:45 EAT — prover verdict "not proven": F1, repeats of a row that conflicts with the stored record
    were logged as duplicates instead of held (D-0003 rule 6); F2, no test guarded log privacy or exact money text.
    Fixed and tested (each break now caught); PID logging wording clarified; held-conflict memory noted in D-0003
    for Ryan. 165 tests, 100% coverage. Prover not re-run. Saved in `v0.1.0-dev.4 - feat(pipeline)`.
15. 2026-12-12 11:51 EAT — PR #4 merged into `v0.1.x` (CI green); branch `v0.1.x--feat/api`.
16. 2026-12-12 11:56 EAT — API built (runs, exceptions, log, employee summary, health, one error shape, `payroll serve`,
    `.run/api`): 193 tests, 100% coverage; nine breaks caught (one only after a wiring test was added). A live run in
    PyCharm found uvicorn's access log printing full PINs: masked and logged as P-0002. Starlette 1.10 warns that its
    test client prefers `httpx2`: left for Ryan. Saved in `v0.1.0-dev.5 - feat(api)`.
17. 2026-12-12 12:02 EAT — PR #5 merged into `v0.1.x` (CI green); branch `v0.1.x--feat/gateway-submission`.
18. 2026-12-12 12:09 EAT — gateway client (same-key retries, Retry-After, cap), submitter (content-hash keys, pending
    records only, per-batch transactions), submit endpoints, `tools/serve_mock_gateway.py`. Live against the real
    gateway: 5 batches through one 503 and one 429, 47 accepted; a fresh database replayed all 5. 239 tests, 100%
    coverage; twelve breaks caught. Prover pass started in the background.
19. 2026-12-12 12:20 EAT — prover verdict "not proven": PA-16/17, a batch that timed out after filing was regrouped
    later (a new record sorting first, or a new batch size), giving a new key and filing 10 records twice; B14, the
    run link for unchanged records was untested. Fixed: unresolved failed batches are resent whole before new
    batching; D-0004 note; docstrings corrected. 243 tests, 100% coverage; each fix proven by undoing it. Prover not
    re-run. Saved in `v0.1.0-dev.6 - feat(gateway)`.
20. 2026-12-12 12:25 EAT — PR #6 merged into `v0.1.x` (CI green, including the real-gateway test); branch
    `v0.1.x--feat/cli-report`.
21. 2026-12-12 12:32 EAT — CLI (`run --submit`, `submit`, `runs`, `exceptions`, `employee`, `report`, `export`), the
    Markdown data-quality report (also `GET /runs/{id}/report`), and the saved run in `output/sample-run/` from a fresh
    database and gateway. A smoke run found the Windows console crashing on non-ASCII output: CLI and report text made
    ASCII, streams set to replace. 268 tests, 100% coverage; seven breaks caught. Saved in `v0.1.0-dev.7 - feat(cli)`.
22. 2026-12-12 12:34 EAT — PR #7 merged into `v0.1.x` (CI green); branch `v0.1.x--chore/delivery`.
23. 2026-12-12 12:36 EAT — Dockerfile (two stages, non-root, health check), compose (API + gateway through the
    launcher, ports on 127.0.0.1), `.dockerignore`, `infra/00-deployment-runbook.md`, the full README (How I worked
    left for Ryan). Compose built and run end to end on random ports (Ryan's PyCharm runs held 8000 and 8099), then
    removed. The runbook's backup command tested.
24. 2026-12-12 12:38 EAT — docs-sync full: 31 docs checked; 8 fixed (PID status, roadmap and limitations; testing;
    CI-CD link; architecture tables; D-0007 note; two README overclaims); 0 conflicts; 0 cannot verify. Saved in
    `v0.1.0-dev.8 - chore(delivery)`.
25. 2026-12-12 12:42 EAT — PR #8 merged into `v0.1.x` (CI green). The build is finished; the release waits on Ryan's
    "How I worked" note.
26. 2026-12-12 12:44 EAT — Ryan closed the session to review the work in a new one. NOW.md and this log written as
    the hand-over and left uncommitted.
