"""The whole pipeline on a real SQLite database: the counts, the exceptions, and re-run safety (D-0003).

Expected numbers come from the hand analysis of the sample file (docs/research/0001-assessment-analysis.md), not from
running the code.
"""

import logging
import sqlite3
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path

import pytest

from payroll_pipeline import pipeline
from payroll_pipeline.ingest.reader import COLUMNS, FileFormatError
from payroll_pipeline.pipeline import run_file, run_payroll
from payroll_pipeline.rules import TaxRules
from payroll_pipeline.storage import repository
from payroll_pipeline.storage.db import connect

SAMPLE = Path(__file__).resolve().parents[2] / "data" / "payroll_sample.csv"
HEADER = ",".join(COLUMNS)

SAMPLE_COUNTS = {
	"rows_read": 64,
	"loaded": 47,
	"inserted": 47,
	"unchanged": 0,
	"rejected": 11,
	"duplicates": 2,
	"conflicts": 4,
	"conflict_groups": 2,
	"fixes": 5,
}


@pytest.fixture
def db(tmp_path: Path) -> Iterator[sqlite3.Connection]:
	connection = connect(tmp_path / "var" / "payroll.db")
	yield connection
	connection.close()


def _record_count(db: sqlite3.Connection) -> int:
	count: int = db.execute("SELECT COUNT(*) FROM payroll_records").fetchone()[0]
	return count


def test_the_sample_gives_the_expected_counts(db: sqlite3.Connection, rules: TaxRules) -> None:
	result = run_file(db, SAMPLE, rules)

	assert result.counts == SAMPLE_COUNTS
	assert _record_count(db) == 47
	stored = repository.get_run(db, result.run_id)
	assert stored is not None
	assert {column: stored[column] for column in SAMPLE_COUNTS} == SAMPLE_COUNTS
	assert stored["file_name"] == "payroll_sample.csv"


def test_every_row_is_accounted_for(db: sqlite3.Connection, rules: TaxRules) -> None:
	counts = run_file(db, SAMPLE, rules).counts

	assert counts["rows_read"] == counts["loaded"] + counts["rejected"] + counts["duplicates"] + counts["conflicts"]


def test_exceptions_list_every_rejected_and_conflicting_line(db: sqlite3.Connection, rules: TaxRules) -> None:
	run_id = run_file(db, SAMPLE, rules).run_id

	exceptions = repository.list_exceptions(db, run_id)

	assert [(e["line_number"], e["kind"]) for e in exceptions] == [
		(4, "rejected"), (7, "rejected"), (10, "rejected"), (24, "rejected"), (27, "rejected"), (32, "rejected"),
		(37, "rejected"), (40, "rejected"), (42, "conflict"), (46, "rejected"), (49, "rejected"), (52, "conflict"),
		(54, "rejected"), (64, "conflict"), (65, "conflict"),
	]  # fmt: skip
	line_42 = next(e for e in exceptions if e["line_number"] == 42)
	assert line_42["reasons"] == [
		"P126478448V 2026-09 appears with different gross salaries (line 42: 85000, line 64: 93500); not loaded"
	]
	assert line_42["row"]["gross_salary"] == "85000"


def test_the_run_log_holds_the_fixes_and_the_duplicates(db: sqlite3.Connection, rules: TaxRules) -> None:
	run_id = run_file(db, SAMPLE, rules).run_id

	log = repository.list_log(db, run_id)

	assert [(entry["line_number"], entry["field"]) for entry in log if entry["kind"] == "fix"] == [
		(5, "period"), (6, "gross_salary"), (9, "kra_pin"), (12, "kra_pin"), (18, "period"),
	]  # fmt: skip
	assert [(entry["line_number"], entry["first_line"]) for entry in log if entry["kind"] == "duplicate"] == [
		(62, 22),
		(63, 35),
	]


def test_stored_paye_matches_the_brief_for_an_85000_salary(db: sqlite3.Connection, rules: TaxRules) -> None:
	run_file(db, SAMPLE, rules)

	# Joseph Mwangi (P126478448V) earns 85,000: the brief's third example. September is held as a conflict.
	summary = repository.employee_summary(db, "P126478448V")

	assert [month["period"] for month in summary] == ["2026-08", "2026-10"]
	assert summary[0]["paye"] == Decimal("15503.60")
	assert summary[0]["taxable_pay"] == Decimal("77067.50")


def test_running_the_same_file_twice_creates_no_duplicates(db: sqlite3.Connection, rules: TaxRules) -> None:
	first = run_file(db, SAMPLE, rules)
	before = db.execute("SELECT * FROM payroll_records ORDER BY id").fetchall()

	second = run_file(db, SAMPLE, rules)

	assert second.run_id != first.run_id
	assert second.counts == {**SAMPLE_COUNTS, "inserted": 0, "unchanged": 47}
	assert _record_count(db) == 47
	after = db.execute("SELECT * FROM payroll_records ORDER BY id").fetchall()
	unchanged_columns = [key for key in before[0].keys() if key != "last_run_id"]  # noqa: SIM118  # sqlite3.Row
	assert [[row[key] for key in unchanged_columns] for row in after] == [
		[row[key] for key in unchanged_columns] for row in before
	]
	assert {row["last_run_id"] for row in after} == {second.run_id}


def test_a_later_file_with_a_different_salary_is_a_conflict_not_an_overwrite(
	db: sqlite3.Connection, rules: TaxRules
) -> None:
	run_payroll(db, f"{HEADER}\nE1,Ann,A123456789B,2026-08,48000,IT,2026-08-28\n", "august.csv", rules)

	second = run_payroll(db, f"{HEADER}\nE1,Ann,A123456789B,2026-08,50000,IT,2026-08-28\n", "corrected.csv", rules)

	assert second.counts["loaded"] == 0
	assert second.counts["conflicts"] == 1
	assert second.counts["conflict_groups"] == 1
	(exception,) = repository.list_exceptions(db, second.run_id)
	assert exception["kind"] == "conflict"
	assert exception["reasons"] == [
		"A123456789B 2026-08 is already stored with gross 48000.00 (run 1, line 2); "
		"this file says 50000; not overwritten"
	]
	assert repository.employee_summary(db, "A123456789B")[0]["gross_salary"] == Decimal("48000.00")


def test_a_failure_part_way_stores_nothing_of_the_run(
	db: sqlite3.Connection, rules: TaxRules, monkeypatch: pytest.MonkeyPatch
) -> None:
	def broken(*_: object) -> None:
		raise RuntimeError("disk full")

	monkeypatch.setattr(pipeline, "calculate_paye", broken)

	with pytest.raises(RuntimeError, match="disk full"):
		run_file(db, SAMPLE, rules)

	assert repository.list_runs(db) == []
	assert _record_count(db) == 0
	assert db.execute("SELECT COUNT(*) FROM run_exceptions").fetchone()[0] == 0


def test_a_file_with_a_bad_header_is_refused_before_a_run_is_stored(db: sqlite3.Connection, rules: TaxRules) -> None:
	with pytest.raises(FileFormatError):
		run_payroll(db, "name,salary\nAnn,100\n", "wrong.csv", rules)

	assert repository.list_runs(db) == []


def test_runs_are_listed_newest_first(db: sqlite3.Connection, rules: TaxRules) -> None:
	first = run_file(db, SAMPLE, rules)
	second = run_file(db, SAMPLE, rules)

	assert [run["id"] for run in repository.list_runs(db)] == [second.run_id, first.run_id]
	assert repository.get_run(db, 999) is None


def test_the_database_file_and_its_folder_are_created(tmp_path: Path) -> None:
	path = tmp_path / "new" / "folder" / "payroll.db"

	connection = connect(path)
	connection.close()

	assert path.exists()


def test_an_in_memory_database_works_for_quick_runs(rules: TaxRules) -> None:
	connection = connect(":memory:")

	assert run_file(connection, SAMPLE, rules).counts == SAMPLE_COUNTS
	connection.close()


def test_repeats_of_a_row_that_conflicts_with_the_stored_record_are_held_too(
	db: sqlite3.Connection, rules: TaxRules
) -> None:
	# Prover finding F1: every row that disagrees with the stored record must reach the reviewer (D-0003 rule 6).
	run_payroll(db, f"{HEADER}\nE1,Ann,A123456789B,2026-08,48000,IT,2026-08-28\n", "august.csv", rules)
	row = "E1,Ann,A123456789B,2026-08,50000,IT,2026-08-28"

	second = run_payroll(db, f"{HEADER}\n{row}\n{row}\n", "corrected.csv", rules)

	assert second.counts["duplicates"] == 0
	assert second.counts["conflicts"] == 2
	assert second.counts["conflict_groups"] == 1
	assert second.counts["rows_read"] == second.counts["loaded"] + second.counts["conflicts"]
	assert [(e["line_number"], e["kind"]) for e in repository.list_exceptions(db, second.run_id)] == [
		(2, "conflict"),
		(3, "conflict"),
	]
	assert [entry for entry in repository.list_log(db, second.run_id) if entry["kind"] == "duplicate"] == []


def test_the_application_log_never_shows_a_pin_or_a_salary(
	db: sqlite3.Connection, rules: TaxRules, caplog: pytest.LogCaptureFixture
) -> None:
	# Prover finding F2 (PID Section 3): logs carry counts and ids, never personal or pay data.
	with caplog.at_level(logging.DEBUG, logger="payroll_pipeline"):
		run_file(db, SAMPLE, rules)

	logged = caplog.text
	assert "run 1 finished" in logged
	for secret in ("A347712782A", "P126478448V", "48000", "85000", "15503.60"):
		assert secret not in logged


def test_money_is_stored_as_exact_two_decimal_text(db: sqlite3.Connection, rules: TaxRules) -> None:
	# Prover finding F2: the stored text itself must be exact cents, not a float or a shortened number.
	run_file(db, SAMPLE, rules)

	row = db.execute(
		"SELECT gross_salary, nssf, shif, housing_levy, taxable_pay, tax_before_relief, paye"
		" FROM payroll_records WHERE kra_pin = 'P126478448V' AND period = '2026-08'"
	).fetchone()

	assert tuple(row) == ("85000.00", "4320.00", "2337.50", "1275.00", "77067.50", "17903.60", "15503.60")
