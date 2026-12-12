# Features

[Etaxfiler payroll pipeline](../../README.md) › [Docs](../README.md) › **Features**

The feature map. Lite process: no per-feature briefs; each feature's rules live in the decision named beside it
(D-0005). The build order is PID Section 9.

| # | Feature | Kind | Priority | Owning module | Requirements | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Tax calculation | core | foundation | `tax.py`, `rules.py` | FR-07 | D-0002 |
| 2 | Cleaning and validation | core | foundation | `ingest/cleaning.py`, `ingest/validation.py` | FR-01–FR-03 | D-0003 |
| 3 | Duplicates and conflicts | core | mvp | `ingest/dedupe.py` | FR-04, FR-05 | D-0003 |
| 4 | Storage and re-run safety | core | mvp | `storage/`, `pipeline.py` | FR-06 | D-0003 |
| 5 | Runs and exceptions API | core | mvp | `api/` | FR-08–FR-11 | D-0001 |
| 6 | Gateway submission | integration | mvp | `gateway/` | FR-12–FR-14 | D-0004 |
| 7 | Saved sample run | quality | mvp | `output/sample-run/` | FR-15 | D-0003 |
| 8 | Command-line interface | supporting | next | `cli.py` | FR-16 | D-0001 |
| 9 | Data-quality report | insight | next | `report.py` | FR-17 | D-0003 |
| 10 | Docker compose and runbook | enabler | next | `Dockerfile`, `compose.yaml`, `infra/` | FR-18 | D-0007 |
| 11 | Terminal UI for runs | supporting | later | `tui.py` | — | cut unless ahead of time |
