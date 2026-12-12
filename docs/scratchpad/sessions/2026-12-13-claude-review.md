---
id: 2026-12-13-claude-review
date: 2026-12-13
agent: Claude Code (Opus 5.5)
branch: v0.1.x--fix/review-findings, then v0.1.x
commits: ["v0.1.0-dev.9 - fix(output)", "v0.1.0-dev.10 - docs(records)", "v0.1.0 - chore(release)"]
problems: [P-0002]
decisions: []
workstream: —
outcome: in-progress
---

# Session 2026-12-13 — review before submission

## Checkpoint

Written: 2026-12-13T02:55+03:00
Task and permission: Ryan's review mission (works, not convoluted, documented, understood from the CSV up); commits
only on his ask; push, PR, merge, release and going public each on his yes.
Done: briefing; Phases A–C; five review fixes; "How I worked" note; voice pass; PR #9 merged into `v0.1.x`; full
docs-sync; release commit `v0.1.0 - chore(release)` on `v0.1.x` (not pushed)
In flight / attempted / failed: a min-width rule for CLI table columns was tried and reverted (the table then
overflowed an 80-column terminal)
Uncommitted: none after `v0.1.0 - chore(release)`
Temporary files: the scratchpad link checker (`check_links.py`), deleted after the release commit
Decided: Ryan runs the prover at the very end, before submission; compose keeps building the image twice
Proposed: none new
Open questions: Q-0001 (no reply by submission)
Lessons: Rich draws Unicode borders on a UTF-8 terminal; only our own text is guaranteed ASCII
Next step: Ryan's prover run on the release commit; then push, release PR, merge, tag, public (each on his yes); then Phase E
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
6. 01:50–01:58 — Phase A finished against both brief PDFs (found in Ryan's Downloads): the provided CSV and mock
   gateway are byte-identical to the originals; the 4 tax examples, 8 band boundaries and 7 floor and cap cases match
   to the cent; every one of the 15 exceptions and 2 duplicates was read beside its raw line and is right; the 47
   loaded rows hide nothing (the 5 fixes; `MERCY ACHIENG` keeps its case by the documented assumption); nothing
   private is tracked. Only the README "How I worked" note is missing from the deliverables.
7. 01:58–02:05 — Phase B, read-only simplicity audit of all 25 source files (about 2,500 lines): layering is one-way
   (ingest → pipeline → storage; API and CLI on top), every file under 300 lines, no business logic in the API or
   CLI. Verdict: not convoluted. Four findings, none a bug: the `gross is None` check in `validate_row` exists for
   the type checker; `run_payroll` is the densest function (cross-run conflicts and held repeats); the gateway
   client is built from settings in two places and total PAYE summed in two; the failed-batch resend rule is the
   hardest idea to explain. Recommendation: change no code before submission; cover all four in Phase E.
8. 02:05–02:15 — README "How I worked" note drafted with Ryan from his answers (Claude Code wrote the code and he
   directed; he spotted the PIN leak; his checks: PR diffs, PyCharm runs, tests and prover, this review; tools:
   his agent skills and workflows, PyCharm, GitHub Actions, Context7) and put in on his yes. The optional "What I
   would not hand to an AI" line is a hidden comment for his own words. Ryan then removed the comment (his choice:
   AGENTS.md shows the rules he set the AI); his editor's Prettier aligned the README tables (whitespace only).
9. 02:20–02:30 — voice pass on Ryan's yes (option B), docs only: the public records moved to first person; the
   private setup removed (handbook, port register, skill names, local and private paths, the PID `owner` comment);
   stale to-dos addressed to Ryan rewritten; Q-0001 records that no answer came; the three `.run` files use the
   project interpreter instead of a local `.venv` path. Session logs and NOW.md left as working records. Checks:
   ruff, format, mypy clean; CI YAML and run-config XML parse; PyCharm `tests` 275 finished, 0 failed.
10. docs-sync quick: every doc mentioning the note, the versions or the removed setup checked; all correct after the
    voice pass; NOW.md rewritten. Saved in `v0.1.0-dev.10 - docs(records)`.
11. 02:30–02:37 — PR #9 pushed and opened ready; CI passed (23 s) on `74485ca`; merged into `v0.1.x` with a merge
    commit after the base was confirmed unmoved; the branch kept.
12. 02:40–02:55 — full docs-sync: 32 docs inventoried and read (session logs and the generated sample report checked,
    not edited); 107 relative links and anchors resolve (the checker was first shown to catch broken ones). Fixed:
    the architecture tables table split by a blank line; the testing page's `tests/fixtures/` claim (the CSVs are
    inline) and its "every block had a prover pass" claim (only tax, pipeline, gateway); the PID's module-size
    claim (two files are 262 and 282 lines); "upsert" in the research note (nothing is ever overwritten); the docs
    front door's "one 6-hour session". Release records: every version file to `0.1.0`, PID Section 0 and 9 (the
    release and what it ships, block 8 and PR #9 in the build log), AGENTS.md status, docs front door, NOW.md. Saved
    in `v0.1.0 - chore(release)`.
