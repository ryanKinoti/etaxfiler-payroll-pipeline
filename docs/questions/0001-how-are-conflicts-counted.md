---
id: Q-0001
title: Does "conflicts" in GET /runs/{id} count rows or PIN-and-period groups?
status: open
raised: 2026-12-11
raised_by: me, drafted with Claude Code, sent to Etaxfiler by email
answered:
answer:
blocks: nothing yet — a default is in place (D-0003)
related: [D-0003]
tags: [data, counts]
---

# Q-0001 — Does "conflicts" in GET /runs/{id} count rows or PIN-and-period groups?

## Why it matters

The reviewers compare our counts with theirs. The sample has 2 PIN-and-period groups with different salaries,
holding 4 rows; "conflicts" could mean either.

## What we know

- The brief says to put all the conflicting rows in a conflict list (assignment, section 2, 2026-12-11).
- I asked Etaxfiler this as the one allowed question (email, 2026-12-11); the answer goes to all candidates.
- No answer had arrived by submission (2026-12-13); the default in D-0003 stands.

## Options

1. Count rows (4): read = loaded + rejected + duplicates + conflicts reconciles to 64. **Recommended default.**
2. Count groups (2).

## Blocks

- Nothing: the API reports `conflicts` (rows) and `conflict_groups` side by side until the answer arrives.

## Answer
