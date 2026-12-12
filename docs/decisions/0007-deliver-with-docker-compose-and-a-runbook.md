---
id: D-0007
title: Deliver with Docker compose and a runbook, no live deploy; API on port 8000
status: proposed
date: 2026-12-12
proposed_by: Claude Code (Opus 5.5)
approved_in_chat: 2026-12-12
accepted:
supersedes: []
related: [D-0001]
tags: [delivery, deployment]
confidence: high
revisit_when: Etaxfiler asks for a hosted demo
---

# D-0007 — Deliver with Docker compose and a runbook, no live deploy; API on port 8000

## Context and Problem Statement

Two readers: a reviewer who clones and runs the repository, and someone who wants to run it on a server.

## Considered Options

1. uv for local runs, plus Docker compose (API + mock gateway) and a server runbook.
2. Also deploy it live to a cloud host.

## Decision Outcome

**Chosen option:** 1, because both readers are served, with no hosting cost, no exposed endpoint, and no time taken
from the core.

**The facts:**

1. API on port 8000 (the convention reviewers expect), overridable with `API_PORT`.
2. The mock gateway's port 8099 and its 127.0.0.1 binding are fixed by the provided file, which stays unchanged.
   Compose runs the gateway in the API container's network (or through a small launcher) so the API can reach it.
3. Ports published to 127.0.0.1 only on a developer machine; the runbook explains a reverse proxy for a server.
4. Runbook: `infra/00-deployment-runbook.md`.

**Confidence:** high.

### Consequences

- Good, because `docker compose up` gives a reviewer the whole system.
- Bad, because there is no URL to click; the README says why.

> **DISCLAIMER NOTE:** port 8000 is not yet in Ryan's port register (`~/.agents/dev-ports.md`); a handbook line is
> proposed separately.

## More Information

- 2026-12-12: of the two workarounds for the gateway's 127.0.0.1 binding, the launcher was chosen:
  `tools/serve_mock_gateway.py` serves the provided handler, unchanged, on 0.0.0.0 in compose and on a free port in
  tests. Compose was built and run end to end (health, upload, submit through the gateway container, masked logs).
