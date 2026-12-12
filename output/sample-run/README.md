# Saved output of one full run

The assessment asks for "the output of one full run (the counts and the exceptions list) saved in the repository".
This folder is that run: `data/payroll_sample.csv`, processed into a fresh database and filed with a fresh copy of the
provided mock gateway, on 2026-12-12.

| File | Holds |
| --- | --- |
| [run.json](run.json) | The counts: 64 read, 47 loaded, 11 rejected, 2 duplicates dropped, 4 conflicting rows (2 groups), 5 fixes |
| [exceptions.json](exceptions.json) | Every rejected or conflicting row: file line (header = line 1), kind, reasons, the row as cleaned |
| [log.json](log.json) | The 5 cleaning fixes and the 2 dropped duplicates |
| [submissions.json](submissions.json) | The 5 gateway batches: key, attempts (batch 3 met a 503, batch 5 a 429), receipt |
| [report.md](report.md) | All of the above as a readable data-quality report |

To make it again (two terminals):

```powershell
uv run python tools/mock_gateway.py
```

```powershell
$env:PAYROLL_DB_PATH = "var/sample.db"; uv run payroll run data/payroll_sample.csv --submit; uv run payroll export 1 --to output/sample-run
```

Start from an empty database (delete `var/sample.db`) and a freshly started gateway, or the run id and the receipts
will differ (a gateway that already knows the keys replays them).
