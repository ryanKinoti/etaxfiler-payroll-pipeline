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
) -> None:
	"""Store a new clean, taxed record. The UNIQUE (kra_pin, period) key refuses a second one."""
	connection.execute(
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
