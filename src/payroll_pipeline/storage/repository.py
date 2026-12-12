"""Every query the project runs. Parameterised SQL only: values never go into the SQL text."""

import json
import sqlite3
from decimal import Decimal
from typing import Any

from payroll_pipeline.tax import PayeBreakdown

COUNT_COLUMNS = (
	"rows_read",
	"loaded",
	"inserted",
	"unchanged",
	"rejected",
	"duplicates",
	"conflicts",
	"conflict_groups",
	"fixes",
)


# ── Runs ─────────────────────────────────────────────────────────────────────


def create_run(connection: sqlite3.Connection, file_name: str, file_sha256: str, started_at: str) -> int:
	"""Start a run and return its id."""
	cursor = connection.execute(
		"INSERT INTO runs (file_name, file_sha256, started_at) VALUES (?, ?, ?)",
		(file_name, file_sha256, started_at),
	)
	assert cursor.lastrowid is not None
	return cursor.lastrowid


def save_counts(connection: sqlite3.Connection, run_id: int, counts: dict[str, int]) -> None:
	"""Store a run's final counts. The column names come from COUNT_COLUMNS, never from the caller."""
	assignments = ", ".join(f"{column} = ?" for column in COUNT_COLUMNS)
	connection.execute(
		f"UPDATE runs SET {assignments} WHERE id = ?",  # column names are the constants above, never input
		(*(counts[column] for column in COUNT_COLUMNS), run_id),
	)


def get_run(connection: sqlite3.Connection, run_id: int) -> sqlite3.Row | None:
	"""Return one run's row, or None if there is no such run."""
	row: sqlite3.Row | None = connection.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
	return row


def list_runs(connection: sqlite3.Connection) -> list[sqlite3.Row]:
	"""Return every run, newest first."""
	return connection.execute("SELECT * FROM runs ORDER BY id DESC").fetchall()


# ── Exceptions and the run log ───────────────────────────────────────────────


def add_exception(
	connection: sqlite3.Connection,
	run_id: int,
	kind: str,
	line_number: int,
	kra_pin: str,
	period: str,
	reasons: list[str],
	row_data: dict[str, Any],
) -> None:
	"""Record a rejected or conflicting row with its reasons."""
	connection.execute(
		"INSERT INTO run_exceptions (run_id, kind, line_number, kra_pin, period, reasons, row_data)"
		" VALUES (?, ?, ?, ?, ?, ?, ?)",
		(run_id, kind, line_number, kra_pin, period, json.dumps(reasons), json.dumps(row_data, default=str)),
	)


def list_exceptions(connection: sqlite3.Connection, run_id: int) -> list[dict[str, Any]]:
	"""Return a run's rejected and conflicting rows, in file order."""
	rows = connection.execute(
		"SELECT kind, line_number, kra_pin, period, reasons, row_data FROM run_exceptions"
		" WHERE run_id = ? ORDER BY line_number",
		(run_id,),
	).fetchall()
	return [
		{
			"kind": row["kind"],
			"line_number": row["line_number"],
			"kra_pin": row["kra_pin"],
			"period": row["period"],
			"reasons": json.loads(row["reasons"]),
			"row": json.loads(row["row_data"]),
		}
		for row in rows
	]


def add_log(connection: sqlite3.Connection, run_id: int, kind: str, line_number: int, detail: dict[str, Any]) -> None:
	"""Record a cleaning fix or a dropped duplicate."""
	connection.execute(
		"INSERT INTO run_log (run_id, kind, line_number, detail) VALUES (?, ?, ?, ?)",
		(run_id, kind, line_number, json.dumps(detail, default=str)),
	)


def list_log(connection: sqlite3.Connection, run_id: int) -> list[dict[str, Any]]:
	"""Return a run's fixes and duplicates, in file order."""
	rows = connection.execute(
		"SELECT kind, line_number, detail FROM run_log WHERE run_id = ? ORDER BY line_number, id",
		(run_id,),
	).fetchall()
	return [{"kind": row["kind"], "line_number": row["line_number"], **json.loads(row["detail"])} for row in rows]


# ── Payroll records ──────────────────────────────────────────────────────────


def find_record(connection: sqlite3.Connection, kra_pin: str, period: str) -> sqlite3.Row | None:
	"""Return the stored record for one employee and month, or None."""
	row: sqlite3.Row | None = connection.execute(
		"SELECT * FROM payroll_records WHERE kra_pin = ? AND period = ?", (kra_pin, period)
	).fetchone()
	return row


def insert_record(
	connection: sqlite3.Connection,
	*,
	run_id: int,
	line_number: int,
	kra_pin: str,
	period: str,
	employee_id: str,
	full_name: str,
	department: str,
	payment_date: str,
	paye: PayeBreakdown,
) -> int:
	"""Store a new clean, taxed record and return its id. The UNIQUE (kra_pin, period) key refuses a second one."""
	cursor = connection.execute(
		"INSERT INTO payroll_records (kra_pin, period, employee_id, full_name, department, payment_date,"
		" gross_salary, nssf, shif, housing_levy, taxable_pay, tax_before_relief, paye,"
		" first_run_id, last_run_id, source_line) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
		(
			kra_pin,
			period,
			employee_id,
			full_name,
			department,
			payment_date,
			str(paye.gross),
			str(paye.nssf),
			str(paye.shif),
			str(paye.housing_levy),
			str(paye.taxable_pay),
			str(paye.tax_before_relief),
			str(paye.paye),
			run_id,
			run_id,
			line_number,
		),
	)
	assert cursor.lastrowid is not None
	return cursor.lastrowid


def link_run_record(connection: sqlite3.Connection, run_id: int, record_id: int) -> None:
	"""Note that a run delivered this record (new or unchanged), so `submit` knows what belongs to the run."""
	connection.execute("INSERT OR IGNORE INTO run_records (run_id, record_id) VALUES (?, ?)", (run_id, record_id))


def mark_seen(connection: sqlite3.Connection, record_id: int, run_id: int) -> None:
	"""Note that a later run delivered the same record again, unchanged."""
	connection.execute("UPDATE payroll_records SET last_run_id = ? WHERE id = ?", (run_id, record_id))


SUMMARY_MONEY = ("gross_salary", "nssf", "shif", "housing_levy", "taxable_pay", "tax_before_relief", "paye")


def employee_summary(connection: sqlite3.Connection, kra_pin: str) -> list[dict[str, Any]]:
	"""Return one employee's records by month, oldest first, with money as exact Decimals."""
	rows = connection.execute(
		f"SELECT period, {', '.join(SUMMARY_MONEY)} FROM payroll_records WHERE kra_pin = ? ORDER BY period",
		(kra_pin,),
	).fetchall()
	return [{"period": row["period"], **{column: Decimal(row[column]) for column in SUMMARY_MONEY}} for row in rows]


# ── Gateway submissions ──────────────────────────────────────────────────────


def pending_records(connection: sqlite3.Connection, run_id: int) -> list[sqlite3.Row]:
	"""A run's records still to file: not accepted by the gateway, and not rejected by it (those need a person).

	Sorted by PIN and period, so the same records always form the same batches and the same keys.
	"""
	return connection.execute(
		"SELECT pr.id, pr.kra_pin, pr.period, pr.paye FROM run_records AS rr"
		" JOIN payroll_records AS pr ON pr.id = rr.record_id"
		" WHERE rr.run_id = ? AND pr.id NOT IN ("
		"   SELECT record_id FROM submission_records WHERE outcome IN ('accepted', 'rejected'))"
		" ORDER BY pr.kra_pin, pr.period",
		(run_id,),
	).fetchall()


def unresolved_failed_batches(connection: sqlite3.Connection) -> list[list[sqlite3.Row]]:
	"""Failed batches whose key has never been processed since, oldest first, each as its exact list of records.

	A failed batch may still have reached the gateway (a timeout after it was filed). Resending it as the same
	records keeps the same key, so the gateway replays instead of filing again.
	"""
	keys = connection.execute(
		"SELECT idempotency_key, MIN(id) AS first_id FROM submission_batches AS failed"
		" WHERE status = 'failed' AND NOT EXISTS ("
		"   SELECT 1 FROM submission_batches AS done"
		"   WHERE done.idempotency_key = failed.idempotency_key AND done.status = 'processed')"
		" GROUP BY idempotency_key ORDER BY first_id"
	).fetchall()
	return [
		connection.execute(
			"SELECT pr.id, pr.kra_pin, pr.period, pr.paye FROM submission_records AS sr"
			" JOIN payroll_records AS pr ON pr.id = sr.record_id WHERE sr.batch_id = ? ORDER BY sr.id",
			(row["first_id"],),
		).fetchall()
		for row in keys
	]


def save_batch(connection: sqlite3.Connection, run_id: int, batch: dict[str, Any]) -> int:
	"""Store one batch's outcome and return its id. `batch` holds the submission_batches columns."""
	cursor = connection.execute(
		"INSERT INTO submission_batches (run_id, idempotency_key, status, attempts, http_status, receipt,"
		" accepted, rejected, replayed, error, submitted_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
		(
			run_id,
			batch["idempotency_key"],
			batch["status"],
			batch["attempts"],
			batch["http_status"],
			batch["receipt"],
			batch["accepted"],
			batch["rejected"],
			int(batch["replayed"]),
			batch["error"],
			batch["submitted_at"],
		),
	)
	assert cursor.lastrowid is not None
	return cursor.lastrowid


def add_submission_record(
	connection: sqlite3.Connection, batch_id: int, record_id: int, outcome: str, reason: str | None
) -> None:
	"""Store what the gateway said about one record in one batch."""
	connection.execute(
		"INSERT INTO submission_records (batch_id, record_id, outcome, reason) VALUES (?, ?, ?, ?)",
		(batch_id, record_id, outcome, reason),
	)


def list_batches(connection: sqlite3.Connection, run_id: int) -> list[dict[str, Any]]:
	"""A run's submitted batches, oldest first, each with the records the gateway rejected or that failed."""
	batches = connection.execute("SELECT * FROM submission_batches WHERE run_id = ? ORDER BY id", (run_id,)).fetchall()
	result = []
	for batch in batches:
		problems = connection.execute(
			"SELECT pr.kra_pin, pr.period, sr.outcome, sr.reason FROM submission_records AS sr"
			" JOIN payroll_records AS pr ON pr.id = sr.record_id"
			" WHERE sr.batch_id = ? AND sr.outcome != 'accepted' ORDER BY sr.id",
			(batch["id"],),
		).fetchall()
		result.append(
			{
				**{key: batch[key] for key in batch.keys()},  # noqa: SIM118  # sqlite3.Row iterates values
				"replayed": bool(batch["replayed"]),
				"problems": [
					dict(zip(("kra_pin", "period", "outcome", "reason"), row, strict=True)) for row in problems
				],
			}
		)
	return result
