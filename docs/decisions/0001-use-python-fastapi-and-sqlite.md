---
id: D-0001
title: Use Python 3.13, FastAPI, built-in sqlite3, httpx, Typer, pytest and uv
status: proposed
date: 2026-12-12
proposed_by: Claude Code (Opus 5.5)
approved_in_chat: 2026-12-12
accepted:
supersedes: []
related: [D-0006]
tags: [stack]
confidence: high
revisit_when: the project outgrows one file per run, or needs more than one writer at a time
---

# D-0001 — Use Python 3.13, FastAPI, built-in sqlite3, httpx, Typer, pytest and uv

## Context and Problem Statement

The brief allows a Python (FastAPI, Flask, Django) or Node.js (Express, Fastify, NestJS) backend and any database.
The reviewer must run it on their own machine, and Ryan must explain and change it live in a 45-minute interview.

## Decision Drivers

- Exact money maths (the brief forbids floating point).
- Starts first time on a reviewer's machine, with few commands.
- Small enough to explain line by line; no framework magic.
- Ryan's daily language is Python; the live change happens under time pressure.

## Considered Options

1. Python 3.13 + FastAPI + built-in `sqlite3` + httpx + Typer + pytest, managed by uv.
2. Python + Flask or Django + SQLAlchemy ORM.
3. Node.js (TypeScript) + Fastify + better-sqlite3 + Vitest.

## Decision Outcome

**Chosen option:** 1, because `Decimal` is in the standard library, FastAPI gives typed responses and a free `/docs`
page for reviewers, plain SQL in `sqlite3` has nothing hidden to defend, httpx's `MockTransport` fakes the gateway in
tests, and uv installs the pinned Python and the locked dependencies in one command.

**Confidence:** high — every piece is mainstream, and the brief names FastAPI.

### Consequences

- Good, because a reviewer runs `uv sync` and everything, Python included, is installed.
- Good, because SQLite needs no server; a unique key on (PIN, period) makes re-runs safe.
- Bad, because Node.js would need a decimal library for money; not chosen, so no cost here.
- Bad, because SQLite has one writer; fine for one operator.

### Confirmation

CI runs ruff, mypy and pytest on every push; the README's commands are run from a fresh clone before release.

## Revisit When

Several operators or files at once, or a hosted multi-user service: then PostgreSQL behind the same storage layer.

## More Information

- Versions (PyPI, checked 2026-12-11): FastAPI 0.167.0, uvicorn 0.56.0, python-multipart 0.0.34 (FastAPI needs it
  for uploads), httpx 0.29.0, Typer 0.29.3, Rich 15.0.0, pytest 9.2.0, pytest-cov 7.1.0, ruff 0.17.7, mypy 2.4.1.
- FastAPI layout follows its "Bigger Applications" guide (APIRouter per area), checked with Context7 on 2026-12-11.
- 2026-12-12: FastAPI 0.168.0 was released after the first check; `uv.lock` pins it (with Starlette 1.10.0 and
  Pydantic 2.14.4).
