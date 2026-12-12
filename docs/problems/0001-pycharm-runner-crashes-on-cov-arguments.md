---
id: P-0001
title: PyCharm's test runner exits 1 when the run configuration passes --cov
status: resolved
severity: minor
first_noticed: 2026-12-12
resolved: 2026-12-12
raised_by: Claude Code (Opus 5.5)
related: []
tags: [tooling, tests, pycharm]
watch_for: "KeyError: 'name'" in teamcity/pytest_plugin.py, or the IDE run exits 1 with every test passed
---

# P-0001 — PyCharm's test runner exits 1 when the run configuration passes --cov

## Symptoms

- The shared **tests** run configuration, run in PyCharm 2026.3, exited with code 1 although all 56 tests passed
  (0 `testFailed` messages in the run log).
- The log ended in `KeyError: 'name'`, raised inside PyCharm's own helper `teamcity/pytest_plugin.py` while it tried
  to report coverage statistics ("Coverage statistics reporting failed").

## Impact

- A green suite looked red in the IDE: misleading during the live interview, and it would make an agent think tests
  failed. About ten minutes to diagnose. No effect on the command line or CI.

## Root Cause

- The configuration passed `--cov=payroll_pipeline --cov-report=term-missing` (added at scaffold). PyCharm's
  TeamCity reporting plugin then tries to publish pytest-cov's figures and crashes on a message it builds without a
  `name`. The bug is in PyCharm's helper, not in the project.

## Resolution

- `.run/tests.run.xml`: the additional arguments are now empty. In the IDE, coverage comes from PyCharm's own
  "Run with Coverage"; the command line and CI keep `--cov` (`pyproject.toml`, `.github/workflows/ci.yaml`).

## Prevention

- Keep pytest-cov arguments out of IDE run configurations. Agents running tests through the IDE count
  `testFailed` messages in the log before trusting the exit code.

## Lessons

- A runner's exit code can fail for reasons outside the tests: read what failed before acting on it.
- PyCharm holds run configurations in memory: after editing a `.run/` file outside the IDE, reload it there
  (File › Reload All from Disk) or the old version keeps running — and may be written back over the edit.
