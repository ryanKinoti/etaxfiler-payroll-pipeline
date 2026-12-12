"""The data-quality report is built only from what a run stored."""

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from payroll_pipeline.gateway.submitter import submit_run
from payroll_pipeline.pipeline import run_file
from payroll_pipeline.report import _cell, render_report
from payroll_pipeline.rules import TaxRules
from payroll_pipeline.storage.db import connect
from tests.fakes import FakeGateway, fake_client

SAMPLE = Path(__file__).resolve().parents[2] / "data" / "payroll_sample.csv"


@pytest.fixture
def db(tmp_path: Path) -> Iterator[sqlite3.Connection]:
	connection = connect(tmp_path / "payroll.db")
	yield connection
	connection.close()


def test_there_is_no_report_for_an_unknown_run(db: sqlite3.Connection) -> None:
	assert render_report(db, 1) is None


def test_the_report_shows_every_section_of_a_run(db: sqlite3.Connection, rules: TaxRules) -> None:
	run_id = run_file(db, SAMPLE, rules).run_id

	text = render_report(db, run_id)

	assert text is not None
	assert "| 64 | 47 | 11 | 2 | 4 / 2 | 5 |" in text
	assert "Check: 64 read = 47 + 11 + 2 + 4 -> every row is accounted for." in text
	assert "| 6 | gross_salary | KES 62,000 | 62000 |" in text
	assert "| 62 | 22 | none |" in text
	assert "| 7 | gross salary -45000 must be above zero |" in text
	assert "| 42 | P126478448V | 2026-09 | 85000 |" in text
	assert "Not submitted yet." in text
	assert text.isascii()


def test_the_report_shows_batches_receipts_and_problems(
	db: sqlite3.Connection, rules: TaxRules, gateway: FakeGateway
) -> None:
	run_id = run_file(db, SAMPLE, rules).run_id
	gateway.reject_pin = "P126478448V"
	submit_run(db, run_id, fake_client(gateway), batch_size=10)

	text = render_report(db, run_id) or ""

	assert "| processed | 1 | RCPT-00001 |" in text
	assert "| P126478448V | 2026-08 | rejected | invalid kra_pin |" in text


def test_a_run_whose_counts_do_not_balance_says_so(db: sqlite3.Connection, rules: TaxRules) -> None:
	run_id = run_file(db, SAMPLE, rules).run_id
	with db:
		db.execute("UPDATE runs SET loaded = 46 WHERE id = ?", (run_id,))

	assert "DOES NOT BALANCE" in (render_report(db, run_id) or "")


def test_table_cells_cannot_break_the_table() -> None:
	assert _cell("a|b\nc") == "a\\|b c"
