"""One run of the pipeline: read → clean → validate → dedupe → tax → store, with every row accounted for (D-0003).

The run is one database transaction: it is stored completely or not at all. The counts always reconcile:

	rows_read = loaded + rejected + duplicates + conflicts      (loaded = inserted + unchanged)

Running the same file again is safe. A (PIN, period) already stored with the same gross is counted as `unchanged`
and nothing is written twice. Already stored with a *different* gross, it is a conflict: the stored record is never
overwritten by a guess.
"""

import hashlib
import logging
import sqlite3
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from payroll_pipeline.ingest.cleaning import CleanRow, clean_row
from payroll_pipeline.ingest.dedupe import dedupe
from payroll_pipeline.ingest.reader import decode, read_rows
from payroll_pipeline.ingest.validation import RejectedRow, ValidRow, validate_row
from payroll_pipeline.rules import TaxRules
from payroll_pipeline.storage import repository
from payroll_pipeline.tax import calculate_paye

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RunResult:
	"""What a finished run reports: its id and its counts (the same numbers GET /runs/{id} returns)."""

	run_id: int
	counts: dict[str, int]


def _row_data(row: CleanRow | ValidRow) -> dict[str, str]:
	"""The row's values as text, for a reviewer reading an exception (fixes are in the run log)."""
	data = asdict(row)
	data.pop("fixes", None)
	data.pop("shape_problem", None)
	data.pop("line_number")
	return {key: str(value) for key, value in data.items()}


def _store_unique_row(
	connection: sqlite3.Connection, run_id: int, row: ValidRow, rules: TaxRules
) -> tuple[str, str | None]:
	"""Store one unique valid row, or hold it as a conflict with the stored record.

	Returns:
		("inserted" | "unchanged", None), or ("conflict", the reason given to the reviewer).
	"""
	stored = repository.find_record(connection, row.kra_pin, row.period)
	if stored is None:
		record_id = repository.insert_record(
			connection,
			run_id=run_id,
			line_number=row.line_number,
			kra_pin=row.kra_pin,
			period=row.period,
			employee_id=row.employee_id,
			full_name=row.full_name,
			department=row.department,
			payment_date=row.payment_date,
			paye=calculate_paye(row.gross_salary, rules),
		)
		repository.link_run_record(connection, run_id, record_id)
		return "inserted", None
	if Decimal(stored["gross_salary"]) == row.gross_salary:
		repository.mark_seen(connection, stored["id"], run_id)
		repository.link_run_record(connection, run_id, stored["id"])
		return "unchanged", None
	reason = (
		f"{row.kra_pin} {row.period} is already stored with gross {stored['gross_salary']} "
		f"(run {stored['first_run_id']}, line {stored['source_line']}); this file says {row.gross_salary}; "
		"not overwritten"
	)
	repository.add_exception(
		connection, run_id, "conflict", row.line_number, row.kra_pin, row.period, [reason], _row_data(row)
	)
	return "conflict", reason


def run_payroll(connection: sqlite3.Connection, text: str, file_name: str, rules: TaxRules) -> RunResult:
	"""Run the whole pipeline on one file's text and store the outcome.

	Args:
		connection: An open database connection.
		text: The whole CSV, decoded.
		file_name: Where it came from, for the run record.
		rules: The tax rules.

	Returns:
		The new run's id and counts.

	Raises:
		FileFormatError: The file as a whole cannot be read (empty, wrong header); no run is stored.
	"""
	raw_rows = list(read_rows(text))  # a file-level problem stops here, before anything is written
	cleaned = [clean_row(raw) for raw in raw_rows]
	started_at = datetime.now(UTC).isoformat(timespec="seconds")
	file_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()

	with connection:  # one transaction: committed if the block finishes, rolled back if anything raises
		run_id = repository.create_run(connection, file_name, file_sha256, started_at)

		for row in cleaned:
			for fix in row.fixes:
				repository.add_log(connection, run_id, "fix", row.line_number, asdict(fix))

		valid: list[ValidRow] = []
		rejected = 0
		for row in cleaned:
			outcome = validate_row(row, rules.tax_year)
			if isinstance(outcome, RejectedRow):
				rejected += 1
				repository.add_exception(
					connection, run_id, "rejected", row.line_number, row.kra_pin, row.period,
					list(outcome.reasons), _row_data(row),
				)  # fmt: skip
			else:
				valid.append(outcome)

		split = dedupe(valid)
		for group in split.conflicts:
			for member in group.rows:
				repository.add_exception(
					connection, run_id, "conflict", member.line_number, member.kra_pin, member.period,
					[group.reason], _row_data(member),
				)  # fmt: skip

		outcomes: list[str] = []
		held_with: dict[int, str] = {}  # first row's line → why it conflicts with the stored record
		for unique_row in split.unique:
			stored_as, reason = _store_unique_row(connection, run_id, unique_row, rules)
			outcomes.append(stored_as)
			if reason is not None:
				held_with[unique_row.line_number] = reason

		# A repeat shares its first row's fate: if that row conflicts with the stored record, the repeat is held
		# with it, so every row that disagrees reaches the reviewer (D-0003 rule 6). Otherwise it is a duplicate.
		held_repeats = 0
		for duplicate in split.duplicates:
			repeat = duplicate.row
			if duplicate.first_line in held_with:
				held_repeats += 1
				repository.add_exception(
					connection, run_id, "conflict", repeat.line_number, repeat.kra_pin, repeat.period,
					[held_with[duplicate.first_line]], _row_data(repeat),
				)  # fmt: skip
			else:
				detail = {"first_line": duplicate.first_line, "differences": list(duplicate.differences)}
				repository.add_log(connection, run_id, "duplicate", repeat.line_number, detail)

		counts = {
			"rows_read": len(raw_rows),
			"loaded": outcomes.count("inserted") + outcomes.count("unchanged"),
			"inserted": outcomes.count("inserted"),
			"unchanged": outcomes.count("unchanged"),
			"rejected": rejected,
			"duplicates": len(split.duplicates) - held_repeats,
			"conflicts": sum(len(group.rows) for group in split.conflicts) + len(held_with) + held_repeats,
			"conflict_groups": len(split.conflicts) + len(held_with),
			"fixes": sum(len(row.fixes) for row in cleaned),
		}
		repository.save_counts(connection, run_id, counts)

	logger.info("run %s finished: %s", run_id, counts)  # counts only: never a PIN or a salary
	return RunResult(run_id=run_id, counts=counts)


def run_file(connection: sqlite3.Connection, path: Path, rules: TaxRules) -> RunResult:
	"""Run the pipeline on a CSV file on disk.

	Raises:
		FileFormatError: The file is not UTF-8, is empty, or has the wrong header.
	"""
	return run_payroll(connection, decode(path.read_bytes()), path.name, rules)
