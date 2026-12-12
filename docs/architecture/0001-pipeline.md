# 0001 — The pipeline

[Etaxfiler payroll pipeline](../../README.md) › [Docs](../README.md) › [Architecture](README.md) › **0001 The pipeline**

## One run, step by step

```text
 bytes ──decode──▶ text ──read──▶ RawRow (+line no.)            ingest/reader.py
                                     │  wrong header / not UTF-8 → FileFormatError: nothing stored
                                     ▼
                                  clean ──▶ CleanRow + Fix log   ingest/cleaning.py      (never rejects)
                                     ▼
                                validate ─┬─▶ RejectedRow (every reason)              → run_exceptions 'rejected'
                                          ▼                                              ingest/validation.py
                                       ValidRow
                                          ▼
                                   dedupe by (PIN, period) ─┬─▶ Duplicate (dropped)   → run_log 'duplicate'
                                          │                 └─▶ ConflictGroup (held)  → run_exceptions 'conflict'
                                          ▼                                              ingest/dedupe.py
                                     unique rows
                                          ▼
                       already stored? ─┬─ no ─────────▶ calculate PAYE, INSERT        → inserted
                                        ├─ same gross ─▶ touch last_run_id             → unchanged
                                        └─ other gross ▶ never overwrite; its repeats  → run_exceptions 'conflict'
                                                         are held with it
                                                                                         pipeline.py, tax.py
```

All of it runs inside **one database transaction** (`with connection:` in `pipeline.py`): if anything fails, the
whole run is rolled back and nothing of it is stored.

## The counts

```text
rows_read = loaded + rejected + duplicates + conflicts          loaded = inserted + unchanged
```

| Count | Sample file, first run | Sample file, second run |
| --- | --- | --- |
| rows_read | 64 | 64 |
| loaded | 47 | 47 |
| inserted / unchanged | 47 / 0 | 0 / 47 |
| rejected | 11 | 11 |
| duplicates | 2 | 2 |
| conflicts (rows) / conflict_groups | 4 / 2 | 4 / 2 |
| fixes | 5 | 5 |

A second run of the same file writes no new record; every run still reports its own exceptions, because a run is a
report on one file.

## The tables (`storage/schema.sql`)

| Table | One row per | Key points |
| --- | --- | --- |
| `runs` | pipeline run | file name, sha256, start time, the counts above |
| `payroll_records` | employee and month | `UNIQUE (kra_pin, period)`; money as exact decimal text; first and last run |
| `run_exceptions` | rejected or conflicting row | line number, kind, reasons (JSON list), the row as cleaned (JSON) |
| `run_log` | cleaning fix or dropped duplicate | line number, detail (JSON) |

| `run_records` | record a run delivered | which records `submit` sends for that run |

The submission tables are described in [0002 Filing with the gateway](0002-gateway-submission.md).

Money is `TEXT` because SQLite has no decimal type and `REAL` is a float; it is read back into `Decimal`.
