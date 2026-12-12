---
id: D-0006
title: Indent Python with tabs
status: proposed
date: 2026-12-12
proposed_by: Claude Code (Opus 5.5)
approved_in_chat: 2026-12-11
accepted:
supersedes: []
related: [D-0001]
tags: [style]
confidence: medium
revisit_when: Etaxfiler's own code style is known, or a reviewer objects
---

# D-0006 — Indent Python with tabs

## Context and Problem Statement

Ryan's standard is tabs. PEP 8, and most Python reviewers, expect four spaces. The repository will be public.

## Considered Options

1. Tabs, enforced by `ruff format` (`indent-style = "tab"`).
2. Four spaces (PEP 8, ruff's default).

## Decision Outcome

**Chosen option:** 1, Ryan's choice (2026-12-11): consistent with all his other work.

**Confidence:** medium — a reviewer may notice it; the formatter makes it consistent, and `pyproject.toml` shows it
is deliberate.

### Consequences

- Good, because every file is formatted the same way by one command.
- Bad, because ruff's W191 (tab indentation) and E101 lint rules must stay off.

### Confirmation

`ruff format --check` in CI.
