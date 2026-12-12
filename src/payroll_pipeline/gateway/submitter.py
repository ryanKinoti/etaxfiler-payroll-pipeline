"""File a run's PAYE records with the gateway, in batches, without filing any record twice (D-0004).

Four guards against double filing, from the outside in:

1. Only records not yet accepted (or rejected) are sent: a second `submit` of a finished run sends nothing.
2. Each batch's Idempotency-Key is the sha256 of its records, so the same records always carry the same key, and a
   resend is answered from the gateway's store instead of being filed again.
3. Retries reuse that key (see `client.py`).
4. A batch that failed may still have reached the gateway (say, a timeout after it was filed). Until that key has
   been processed, its records are only ever resent together, as the same batch, under the same key: they are never
   regrouped with other records, which would make a new key and file them again.

Each batch's outcome is stored in its own transaction as soon as the gateway answers. If the process dies between
the gateway accepting a batch and our write, the next `submit` rebuilds the same batch with the same key, and the
gateway replays its answer, which is then stored.

The guarantee holds as long as the gateway remembers its keys. The provided mock forgets them when it restarts; our
own records (guard 1) still stop a resend of anything already accepted.
"""

import hashlib
import json
import logging
import sqlite3
from dataclasses import dataclass, field
from datetime import UTC, datetime

from payroll_pipeline.gateway.client import GatewayClient, GatewayError
from payroll_pipeline.storage import repository

logger = logging.getLogger(__name__)


def idempotency_key(records: list[dict[str, str]]) -> str:
	"""The batch's fingerprint: sha256 of its records as canonical JSON (sorted keys, no spaces)."""
	canonical = json.dumps(records, sort_keys=True, separators=(",", ":"))
	return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def batches_of(rows: list[sqlite3.Row], size: int) -> list[list[sqlite3.Row]]:
	"""Split rows into consecutive batches of at most `size`; never an empty batch (the gateway refuses those)."""
	return [rows[start : start + size] for start in range(0, len(rows), size)]


@dataclass
class SubmissionResult:
	"""What one `submit` did, in totals and per batch."""

	run_id: int
	batches: int = 0
	accepted: int = 0
	rejected: int = 0
	failed: int = 0
	receipts: list[str] = field(default_factory=list)


def _rejections(body: dict[str, object], size: int) -> dict[int, str]:
	"""Map the gateway's per-record rejections to batch positions. An index outside the batch is ignored."""
	rejected = body.get("rejected", [])
	found: dict[int, str] = {}
	if isinstance(rejected, list):
		for item in rejected:
			if isinstance(item, dict) and isinstance(item.get("index"), int) and 0 <= item["index"] < size:
				found[item["index"]] = str(item.get("reason", "rejected by the gateway"))
	return found


def plan_batches(connection: sqlite3.Connection, run_id: int, batch_size: int) -> list[list[sqlite3.Row]]:
	"""Decide what to send: unresolved failed batches first, exactly as they were, then new batches of the rest.

	A failed batch is resent whole when it holds any record of this run, even records of another run that share it:
	they have not been filed either, and splitting the batch would change its key.
	"""
	pending = repository.pending_records(connection, run_id)
	pending_ids = {row["id"] for row in pending}
	planned: list[list[sqlite3.Row]] = []
	claimed: set[int] = set()
	for batch in repository.unresolved_failed_batches(connection):
		ids = {row["id"] for row in batch}
		if ids & pending_ids and not ids & claimed:
			planned.append(batch)
			claimed |= ids
	remaining = [row for row in pending if row["id"] not in claimed]
	return planned + batches_of(remaining, batch_size)


def _file_batch(
	connection: sqlite3.Connection,
	run_id: int,
	client: GatewayClient,
	batch: list[sqlite3.Row],
	result: SubmissionResult,
) -> None:
	"""Send one batch, then store its outcome and every record's outcome in one transaction."""
	records = [{"kra_pin": row["kra_pin"], "period": row["period"], "paye": row["paye"]} for row in batch]
	key = idempotency_key(records)
	outcome: dict[str, object] = {
		"idempotency_key": key,
		"submitted_at": datetime.now(UTC).isoformat(timespec="seconds"),
		"receipt": None,
		"error": None,
		"replayed": False,
		"accepted": 0,
		"rejected": 0,
	}
	try:
		reply = client.post_batch(records, key)
	except GatewayError as error:
		outcome |= {"status": "failed", "attempts": error.attempts, "http_status": error.status, "error": str(error)}
		per_record: dict[int, tuple[str, str | None]] = {index: ("failed", str(error)) for index in range(len(batch))}
		result.failed += len(batch)
	else:
		rejections = _rejections(reply.body, len(batch))
		per_record = {
			index: ("rejected", rejections[index]) if index in rejections else ("accepted", None)
			for index in range(len(batch))
		}
		outcome |= {
			"status": "processed",
			"attempts": reply.attempts,
			"http_status": 200,
			"receipt": str(reply.body.get("receipt", "")) or None,
			"replayed": reply.replayed,
			"accepted": len(batch) - len(rejections),
			"rejected": len(rejections),
		}
		result.accepted += len(batch) - len(rejections)
		result.rejected += len(rejections)
		if outcome["receipt"]:
			result.receipts.append(str(outcome["receipt"]))

	with connection:  # this batch's outcome is stored whole, straight after the gateway's answer
		batch_id = repository.save_batch(connection, run_id, outcome)
		for index, row in enumerate(batch):
			state, reason = per_record[index]
			repository.add_submission_record(connection, batch_id, row["id"], state, reason)
	result.batches += 1
	logger.info("run %s batch %s: %s after %s attempt(s)", run_id, batch_id, outcome["status"], outcome["attempts"])


def submit_run(connection: sqlite3.Connection, run_id: int, client: GatewayClient, batch_size: int) -> SubmissionResult:
	"""File every pending record of a run.

	Args:
		connection: An open database connection.
		run_id: The run whose records to file.
		client: The gateway client.
		batch_size: Records per request (for new batches; a failed batch is resent at its own size).

	Returns:
		The totals; per-batch detail is stored (`repository.list_batches`).
	"""
	result = SubmissionResult(run_id=run_id)
	for batch in plan_batches(connection, run_id, batch_size):
		_file_batch(connection, run_id, client, batch, result)
	return result
