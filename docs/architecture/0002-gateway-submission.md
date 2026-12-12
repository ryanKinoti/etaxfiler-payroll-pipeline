# 0002 — Filing with the gateway

[Etaxfiler payroll pipeline](../../README.md) › [Docs](../README.md) › [Architecture](README.md) › **0002 Filing with the gateway**

## One submit, step by step

```text
POST /runs/{id}/submit                                                   api/routers/runs.py
   │
   ▼
pending records of the run  ── not accepted, not rejected, sorted by PIN and period   storage/repository.py
   │
   ▼
unresolved failed batches first, exactly as they were; then batches of 10 of the rest   gateway/submitter.py
   │   key = sha256(records as canonical JSON)
   │
   ▼  for each batch
post_batch(records, key) ─────────────────────────────────────────────── gateway/client.py
   │   attempt 1 ── 200 ─────────────────────────────▶ reply (receipt, per-record rejections)
   │      │ 503 / 429 / timeout / dropped connection
   │      ▼ wait: Retry-After if given, else 0.5 s, 1 s, 2 s … (cap 8 s)
   │   attempt 2 … 5, SAME key ── 200 ────────────────▶ reply
   │      │ any other status (400, 422, 500 …) ───────▶ GatewayError: stop at once
   │      ▼ still failing after 5 attempts ────────────▶ GatewayError
   ▼
one transaction per batch: submission_batches + submission_records        (stored straight after the answer)
```

## Why nothing is filed twice

| Danger | Guard |
| --- | --- |
| A retry after the gateway did receive the batch (e.g. a timeout on the answer) | The retry carries the same key; the gateway replays its stored answer |
| `submit` run twice | Accepted records are no longer pending: the second `submit` sends nothing |
| The same file run again | Its records are already accepted: nothing pending |
| Our process dies after the gateway accepted a batch but before we stored it | The next `submit` rebuilds the same batch, so the same key; the gateway replays the answer, which is then stored |
| A batch timed out after the gateway filed it, and later the records would group differently (a new record, a new batch size) | Until its key is processed, a failed batch is resent only whole, as the same records under the same key, before any new batch is formed |
| Our database is lost entirely | Same records → same batches → same keys → replays (as long as the gateway still remembers the keys) |

The key depends only on the records, never on a time, a run id or an attempt number. The gateway replays the stored
answer for a known key even if the body differs, so a key must never be reused for different records: a content hash
guarantees that.

## Outcomes stored

| Table | One row per | Holds |
| --- | --- | --- |
| `submission_batches` | batch sent | key, `processed` or `failed`, attempts, last HTTP status, receipt, accepted / rejected counts, replayed, error |
| `submission_records` | record in a batch | `accepted`, `rejected` (with the gateway's reason) or `failed` (with why) |

- **Rejected** records are not resent: the gateway judged them invalid, so a person must look (`GET /runs/{id}/submissions`).
- **Failed** records stay pending and go again on the next `submit`, with the same keys.

## The provided gateway in tests and Docker

`tools/mock_gateway.py` is kept exactly as delivered and always listens on 127.0.0.1:8099.
`tools/serve_mock_gateway.py` imports its request handler unchanged and serves it on another address: a free port in
tests (`tests/integration/test_mock_gateway.py`), and 0.0.0.0 inside Docker.
