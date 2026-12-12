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

My usual process for my own projects (feature briefs, a full CI standard, a separate review of every step, a
documents check on every commit) does not fit a 6-hour assessment whose brief says "do less, and do it well". The
project will also be public.

## Considered Options

1. The full process.
2. A lite process that keeps the parts a reviewer sees and values.

## Decision Outcome

**Chosen option:** 2.

**Kept:** PID with decision and question records · `AGENTS.md` and `CLAUDE.md` · `NOW.md` and a session log ·
the branch model (`master`, line `v0.1.x`, one work branch per block, merged by PR with a merge commit) · versioned
commit messages · tests proven failing then passing · CI on every push · one full documents check before the release
PR.

**Dropped:** per-feature briefs (one feature map instead) · the full CI standard (a plain `ci.yaml`) · generated
document counts (the docs front door is indexed by hand) · a separate set-up release line · a separate review after
every step (three review passes instead, on the riskiest parts: tax, pipeline, gateway).

**Fixed facts:**

1. The repository lives in its own folder, apart from my other work.
2. GitHub `ryanKinoti/etaxfiler-payroll-pipeline`: private while built, public at submission. A bare `etaxfiler`
   name would read like the company's own repository.
3. Written public-ready from the first commit. Private notes stay outside the repository. The assessment PDFs are
   never committed.
4. Versions: `v0.0.0` inception on `master`, line `v0.1.x` (`v0.1.0-dev.N`), release `v0.1.0`.
5. No licence file (all rights reserved); reviewers may read and run it.
6. The clock: T0 is the inception commit (2026-12-12 11:00 EAT); no timestamps are ever rewritten; planning time
   before T0 is stated in the README.

**Confidence:** high.

### Consequences

- Good, because the time goes into working, tested code, while the history still shows how I work.
- Bad, because some of my usual checks (a generated documents check, a full CI gate) do not run here.

## More Information

- 2026-12-12: also dropped — my usual stored test-run reports (`test-results/`); pytest's own output is the record
  ([docs/testing/README.md](../testing/README.md)).
