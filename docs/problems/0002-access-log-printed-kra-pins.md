---
id: P-0002
title: The web server's access log printed full KRA PINs from request paths
status: resolved
severity: significant
first_noticed: 2026-12-12
resolved: 2026-12-12
raised_by: Claude Code (Opus 5.5), during a live run of the API
related: []
tags: [privacy, logging, api]
watch_for: a full PIN such as P126478448V in uvicorn's "GET /employees/... HTTP/1.1" log lines
---

# P-0002 — The web server's access log printed full KRA PINs from request paths

## Symptoms

- Running the API and calling `GET /employees/P126478448V/summary` wrote
  `"GET /employees/P126478448V/summary HTTP/1.1" 200 OK` to uvicorn's access log.

## Impact

- A KRA PIN is personal data (Kenya's Data Protection Act 2019). PID Section 3 says application logs never print a
  full PIN. Every employee lookup would have leaked one. All 184 tests passed: none ran the real server.

## Root Cause

- The PIN is part of the URL, and uvicorn's access logger prints every request line. Our own logger was clean; the
  web server's was not considered.

## Resolution

- `api/log_privacy.py`: a logging filter on `uvicorn.access` masks PIN-shaped text (`P*********V`) in the message
  and its arguments. `create_app` attaches it once. Tests cover the masking, uvicorn's real record shape, and the
  wiring in `create_app`.
- 2026-12-13, found in the release review: a malformed PIN (`BADPIN`, or a real PIN typed with a digit missing) was
  not PIN-shaped, so it was logged whole. The filter now also masks whatever sits in the PIN position of
  `/employees/...`, valid or not (`B****N`), with tests that fail without it.

## Prevention

- The filter's tests, including one that fails if `create_app` stops attaching it.
- Before calling the API done, run it for real and read its console (the live run is what found this).

## Lessons

- Personal data can leak through logs the project did not write: check the framework's and the server's too.
- A green test suite does not run the real server; one live request found what 184 tests missed.
