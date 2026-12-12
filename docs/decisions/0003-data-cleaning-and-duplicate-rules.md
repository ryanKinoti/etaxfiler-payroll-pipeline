---
id: D-0003
title: Data cleaning, validation, duplicate and conflict rules, and how rows are counted
status: proposed
date: 2026-12-12
proposed_by: Claude Code (Opus 5.5)
approved_in_chat: 2026-12-11
accepted:
supersedes: []
related: [Q-0001]
tags: [data, validation]
confidence: medium
revisit_when: Q-0001 is answered, or a reviewer's counts differ from ours
---

# D-0003 — Data cleaning, validation, duplicate and conflict rules, and how rows are counted

## Context and Problem Statement

The brief names the fixes, the rejection rules and the duplicate/conflict rules, and says the reviewers "know exactly
what is wrong in the file". It leaves open the line-number base, what "identical values" compares, how conflicts are
counted and what happens when a later file changes a stored row.

## Decision Drivers

- Counts that match the reviewers'; nothing dropped silently; "do not guess".
- Every rule small, named and testable, so one can be changed live.

## Considered Options

1. Fix only what is unambiguous; reject everything else with every reason; hold all conflicting rows.
2. Also guess likely fixes (e.g. `2027-01` paid on 2026-08-28 → `2026-08`).

## Decision Outcome

**Chosen option:** 1, because the brief says not to guess.

**The rules:**

1. **Order:** read → clean → validate → dedupe. Rejected rows never count as duplicates or conflicts.
2. **Line number:** the physical file line, header = line 1 (what an editor shows).
3. **Fixes (logged):** trim spaces in every field; uppercase the PIN; amounts may carry a `KES`/`Ksh` prefix and
   thousands commas; periods `YYYY-MM`, `MM/YYYY`, `M/YYYY`, `Mon YYYY`, `Month YYYY` → `YYYY-MM`. Names keep their
   case (changing "MERCY ACHIENG" is not safe).
4. **Rejections (all reasons listed):** PIN not `^[AP]\d{9}[A-Z]$` after cleaning (incl. blank); gross missing, not a
   number, zero, negative or with more than 2 decimals; period blank, unparseable or not a month of the tax year
   (2026, a config value).
5. **Duplicate:** same PIN, period and cleaned gross as an earlier valid row → drop it, log it. Other fields that
   differ are noted in the log.
6. **Conflict:** a PIN-and-period group whose gross values differ → every row of the group goes to the conflict list;
   none is loaded. A group with identical repeats and a different salary is a conflict as a whole.
7. **Re-runs:** rows are upserted on (PIN, period). The same file again inserts nothing (reported as unchanged).
   A later file with a *different* salary for a stored PIN and period is a conflict, not an overwrite.
8. **Counts:** read = loaded + rejected + duplicates + conflict rows. `conflicts` counts rows (4 in the sample);
   `conflict_groups` (2) is reported beside it — see [Q-0001](../questions/0001-how-are-conflicts-counted.md).

**Expected sample result:** read 64 · loaded 47 · rejected 11 · duplicates 2 · conflicts 4 rows in 2 groups.

**Confidence:** medium — the rules are clear; the conflict count unit waits on Q-0001.

### Consequences

- Good, because the counts reconcile exactly, and the API shows both conflict numbers.
- Bad, because a real correction in a later file needs a human to resolve the conflict.

### Confirmation

An integration test asserts the sample's counts and every exception line number; a test runs the file twice.

## More Information

- 2026-12-12 (prover finding F1): rule 6 also applies against the database. When a row conflicts with the stored
  record, its identical repeats in the same file are held with it, not logged as duplicates, so every disagreeing
  row reaches the reviewer.

> **DISCLAIMER NOTE (for Ryan to confirm):** a conflict held in one run is not remembered. If run 1 holds salaries
> 100 and 200 for one PIN and period, and a later file sends only 100, that later run loads 100 as new. The later
> file is treated as the employer's corrected answer; the earlier run's exceptions still show the conflict.
