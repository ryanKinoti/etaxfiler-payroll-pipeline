---
id: D-0005
title: Run this assessment on a lite process; fix its location, names, versions and licence
status: proposed
date: 2026-12-12
proposed_by: Claude Code (Opus 5.5)
approved_in_chat: 2026-12-12
accepted:
supersedes: []
related: []
tags: [process, git]
confidence: high
revisit_when: a later interview round asks for more work on this repository
---

# D-0005 — Run this assessment on a lite process; fix its location, names, versions and licence

## Context and Problem Statement

Ryan's full process (feature briefs, the full CI standard, a prover per step, a docs sync per commit) does not fit a
6-hour assessment whose brief says "do less, and do it well". The project also sits outside the handbook's folder
table, and will be public.

## Considered Options

1. The full process.
2. A lite process that keeps the parts a reviewer sees and values.

## Decision Outcome

**Chosen option:** 2.

**Kept:** PID with decision and question records · `AGENTS.md` and `CLAUDE.md` · `NOW.md` and a session log ·
the branch model (`master`, line `v0.1.x`, one work branch per block, merged by PR with a merge commit) · versioned
commit messages · tests proven failing then passing · CI on every push · one full docs-sync before the release PR.

**Dropped:** per-feature briefs (one feature map instead) · the full project-ci standard (a plain `ci.yaml`) · the
docs tool's generated counts (the front door is indexed by hand) · the `v0.0.x` set-up line · a prover after every
step (three background prover passes: tax, pipeline, gateway).

**Fixed facts:**

1. Folder `D:\programming\interviews\etaxfiler` — Ryan's choice; outside the handbook table (a handbook line is
   proposed separately).
2. GitHub `ryanKinoti/etaxfiler-payroll-pipeline`: private while built, public at submission. A bare `etaxfiler`
   name would read like the company's own repository.
3. Written public-ready from the first commit. Private notes live outside the repo, in
   `D:\programming\interviews\_private\etaxfiler\`. The assessment PDFs are never committed.
4. Versions: `v0.0.0` inception on `master`, line `v0.1.x` (`v0.1.0-dev.N`), release `v0.1.0`.
5. No licence file (all rights reserved); reviewers may read and run it.
6. The clock: T0 is the inception commit (2026-12-12 11:00 EAT); no timestamps are ever rewritten; planning time
   before T0 is stated in the README.

**Confidence:** high.

### Consequences

- Good, because the time goes into working, tested code, while the history still shows how Ryan works.
- Bad, because some handbook checks (docs tool, full CI gate) do not apply; an audit would list them.

## More Information

- 2026-12-12: also dropped — the handbook's `test-results/` run reports; pytest's own output is the record
  ([docs/testing/README.md](../testing/README.md)).
