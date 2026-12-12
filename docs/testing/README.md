# Testing

[Etaxfiler payroll pipeline](../../README.md) › [Docs](../README.md) › **Testing**

## The critical core

These must never break; each has unit tests on every rule and edge case. A separate reviewing agent also checked
the tax, pipeline and gateway blocks (D-0005).

| # | Area | Module | What the tests prove |
| --- | --- | --- | --- |
| 1 | Tax calculation | `tax.py`, `rules.py` | The brief's four examples to the cent; every band boundary and ±0.01; NSSF cap; SHIF minimum; taxable pay and PAYE floored at 0 (D-0002) |
| 2 | Cleaning and validation | `ingest/` | Each fix and each rejection rule alone and combined; every reason listed; line numbers (D-0003) |
| 3 | Duplicates, conflicts, re-runs | `ingest/dedupe.py`, `pipeline.py` | The sample's counts 64 / 47 / 11 / 2 / 4; the same file twice changes nothing (D-0003) |
| 4 | Gateway submission | `gateway/` | Same key on retry; `Retry-After` honoured; the attempt cap; no retry on 4xx; receipts and per-record rejections stored; nothing filed twice (D-0004) |

## Commands

| Task | Command |
| --- | --- |
| All tests | `uv run pytest` |
| One file | `uv run pytest tests/unit/test_settings.py` |
| With coverage (floor 80%) | `uv run pytest --cov=payroll_pipeline --cov-report=term-missing` |
| In PyCharm | the shared run configuration **tests** in `.run/`; for coverage, PyCharm's "Run with Coverage" (P-0001) |

## How tests are written here

- `tests/unit/` — one file per module, no network, no files outside a temporary folder.
- `tests/integration/` — the pipeline end to end on the sample file, the API and the CLI, and the real provided
  gateway (marked `integration`), started on a free port through `tools/serve_mock_gateway.py` so it never clashes
  with a copy already running.
- `tests/fakes.py` — a fake gateway with the real one's idempotency store, which can be told to be down, to lose its
  answers after filing, or to reject a PIN.
- Edge-case CSVs are written inline in each test, a few lines each, next to the assertion that uses them.
- Every test is proven: it fails when the rule it guards is broken on purpose, then passes once restored.

> **DISCLAIMER NOTE:** my usual stored test-run reports (`test-results/`) are not used in this assessment (D-0005);
> pytest's own output is the record.
