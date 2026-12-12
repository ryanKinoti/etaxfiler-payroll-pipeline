---
id: D-0004
title: Submit as a separate step, with content-hash idempotency keys and bounded retries
status: proposed
date: 2026-12-12
proposed_by: Claude Code (Opus 5.5)
approved_in_chat: 2026-12-11
accepted:
supersedes: []
related: []
tags: [integration, gateway]
confidence: high
revisit_when: the gateway documents its own retry or key rules, or batches must survive a process crash mid-run
---

# D-0004 — Submit as a separate step, with content-hash idempotency keys and bounded retries

## Context and Problem Statement

The mock gateway needs an `Idempotency-Key`, fails the first attempt of every 3rd new key with 503 and every 5th with
429 (`Retry-After: 1`), replays the stored answer for a known key — even if the body differs — and forgets every key
when it restarts. The brief asks for safe retries, a retry limit, a stored receipt per batch, and no lost rejections.

## Decision Drivers

- Never file the same record twice: not on a retry, not on a re-run, not after a gateway restart.
- A gateway outage must not break ingestion.

## Considered Options

1. Key = sha256 of the batch's canonical JSON; local records of what was accepted; submit as its own step.
2. Key = run id + batch number.
3. A random key per attempt.

## Decision Outcome

**Chosen option:** 1, because the same records always give the same key (a re-run is replayed, not re-filed), a
different body can never reuse an old key, and our own records stop resubmission even when the gateway has forgotten.
Option 2 re-files on every new run; option 3 re-files on every retry.

**The rules:**

1. Submission is its own step (`POST /runs/{id}/submit`, CLI `submit`, or `run --submit`).
2. It sends the run's clean records not yet accepted, sorted by PIN and period, in batches of 10 (configurable).
   PAYE is sent as a string ("15503.60").
3. Retry on 503, 429, timeouts and connection errors, with the same key. Wait `Retry-After` seconds when given,
   otherwise exponential backoff (0.5 s, 1 s, 2 s …, capped). At most 5 attempts per batch, then the batch is
   stored as `failed` and can be resubmitted later with the same key.
4. Never retry 400, 404 or 422: store the batch as `failed` with the error.
5. Store every receipt; store every per-record rejection with its index mapped back to PIN and period.

**Confidence:** high — matches the gateway's documented behaviour, line by line.

### Consequences

- Good, because a 10-record batch size makes one sample run hit both the 503 (3rd key) and the 429 (5th key).
- Bad, because changing the batch size changes the keys; harmless, since accepted records are never resent.

### Confirmation

Unit tests with a fake gateway (httpx `MockTransport`): 503 then 200, 429 + `Retry-After`, the retry cap, no retry on
422, per-record rejections, same records → same key. An integration test runs against the real mock gateway.

## More Information

- 2026-12-12 (prover findings PA-16, PA-17): the consequence "changing the batch size changes the keys; harmless" was
  wrong after an ambiguous failure. A batch that timed out after the gateway filed it is stored as failed; regrouping
  its records (a new record sorting first, or a new batch size) gave a new key and filed them twice. Rule 6 is added:
  **until a failed batch's key has been processed, its records are resent only as that same batch, under that same
  key, before any new batch is formed.**
- The guarantee depends on the gateway remembering keys. The provided mock forgets them on restart; our records still
  stop a resend of anything already accepted, but a batch whose answer was lost just before such a restart could be
  filed again. A real gateway would keep keys for a stated time; asking for that window is a "with more time" item.
