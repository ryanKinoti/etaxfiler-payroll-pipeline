# Etaxfiler payroll pipeline

My answer to the Etaxfiler Software Development Internship technical assessment, **Track B: Data & Integration**.

A backend-only service that:

1. reads a messy payroll CSV, fixes what can be fixed safely and rejects the rest with a reason and line number;
2. separates repeated rows (duplicates) from rows that disagree (conflicts);
3. stores the clean rows and calculates monthly PAYE with the assessment's simplified rules;
4. exposes runs, exceptions and employee summaries through an HTTP API;
5. files the results with the provided mock tax-authority gateway, safely retried and never filed twice.

> **Status:** being built on 2026-12-12, 11:00–17:00 EAT. Setup, run and test commands, design decisions,
> assumptions, known limitations and the "How I worked" note are added as each part lands.

## Where to look

| What | Where |
| --- | --- |
| Why it is built this way | [PID.md](PID.md) and [docs/decisions/](docs/decisions/README.md) |
| How the brief was read, and every ambiguity | [docs/research/0001-assessment-analysis.md](docs/research/0001-assessment-analysis.md) |
| The one question sent to Etaxfiler | [docs/questions/0001-how-are-conflicts-counted.md](docs/questions/0001-how-are-conflicts-counted.md) |
| Rules for anyone (or any agent) changing the code | [AGENTS.md](AGENTS.md) |
| The docs front door | [docs/README.md](docs/README.md) |

All data in this repository is made up, as the assessment states.
