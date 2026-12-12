# Testing

[Etaxfiler payroll pipeline](../../README.md) › [Docs](../README.md) › **Testing**

## The critical core

These must never break; each has unit tests on every rule and edge case, and each block that builds one gets a
prover pass (D-0005).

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
- `tests/integration/` — the pipeline end to end on the sample file, the API through FastAPI's test client, and the
  real mock gateway (marked `integration`; skipped when port 8099 is busy).
- `tests/fixtures/` — tiny CSVs, one per edge case.
- Every test is proven: it fails when the rule it guards is broken on purpose, then passes once restored.

> **DISCLAIMER NOTE:** the handbook's `test-results/` run reports are not used in this assessment (lite process, D-0005);
> pytest's own output is the record.
