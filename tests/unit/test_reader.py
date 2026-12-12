"""Reading keeps every row and its true file line number (D-0003)."""

from pathlib import Path

import pytest

from payroll_pipeline.ingest.reader import COLUMNS, FileFormatError, read_file, read_rows

HEADER = ",".join(COLUMNS)


def test_line_numbers_start_at_two_because_the_header_is_line_one() -> None:
	rows = list(read_rows(f"{HEADER}\nE1,A,A123456789B,2026-08,100,IT,2026-08-28\nE2,B,P123456789C,2026-08,200,IT,x\n"))

	assert [row.line_number for row in rows] == [2, 3]
	assert rows[0].fields["kra_pin"] == "A123456789B"


def test_a_quoted_field_spanning_lines_keeps_the_next_rows_line_number_true() -> None:
	text = f'{HEADER}\nE1,"Two\nLines",A123456789B,2026-08,100,IT,x\nE2,B,P123456789C,2026-08,200,IT,x\n'

	rows = list(read_rows(text))

	assert [row.line_number for row in rows] == [2, 4]
	assert rows[0].fields["full_name"] == "Two\nLines"


def test_a_quoted_amount_with_a_comma_stays_one_field() -> None:
	(row,) = read_rows(f'{HEADER}\nE1,A,A123456789B,2026-08,"KES 62,000",IT,x\n')

	assert row.fields["gross_salary"] == "KES 62,000"
	assert row.shape_problem is None


def test_blank_lines_are_skipped_but_still_counted_for_line_numbers() -> None:
	rows = list(read_rows(f"{HEADER}\n\nE1,A,A123456789B,2026-08,100,IT,x\n , , \n"))

	assert [row.line_number for row in rows] == [3]


@pytest.mark.parametrize(
	("line", "problem"),
	[
		("E1,A,A123456789B,2026-08,100,IT", "the row has 6 fields; expected 7"),
		("E1,A,A123456789B,2026-08,100,IT,x,extra", "the row has 8 fields; expected 7"),
	],
)
def test_a_row_with_the_wrong_number_of_fields_is_kept_and_flagged(line: str, problem: str) -> None:
	(row,) = read_rows(f"{HEADER}\n{line}\n")

	assert row.shape_problem == problem
	assert set(row.fields) == set(COLUMNS)


def test_header_columns_may_come_in_any_order_and_case() -> None:
	header = "KRA_PIN,employee_id,full_name,period,gross_salary,department,payment_date"

	(row,) = read_rows(f"{header}\nA123456789B,E1,A,2026-08,100,IT,x\n")

	assert row.fields["kra_pin"] == "A123456789B"
	assert row.fields["employee_id"] == "E1"


@pytest.mark.parametrize(
	("text", "message"),
	[
		("", "the file is empty"),
		("employee_id,full_name\nE1,A\n", "missing"),
		(f"{HEADER},bonus\n", "unexpected"),
		(f"{HEADER},period\n", "once each"),
	],
)
def test_a_file_without_the_expected_header_is_refused(text: str, message: str) -> None:
	with pytest.raises(FileFormatError, match=message):
		list(read_rows(text))


def test_read_file_accepts_a_byte_order_mark_and_crlf_endings(tmp_path: Path) -> None:
	path = tmp_path / "payroll.csv"
	path.write_bytes(f"﻿{HEADER}\r\nE1,A,A123456789B,2026-08,100,IT,x\r\n".encode())

	(row,) = read_file(path)

	assert row.line_number == 2
	assert row.fields["employee_id"] == "E1"


def test_read_file_refuses_text_that_is_not_utf8(tmp_path: Path) -> None:
	path = tmp_path / "payroll.csv"
	path.write_bytes(HEADER.encode() + b"\nE1,\xff\xfe,A,2026-08,1,IT,x\n")

	with pytest.raises(FileFormatError, match="not UTF-8"):
		read_file(path)
