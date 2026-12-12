"""Cleaning fixes only what is unambiguous, and records every change (D-0003)."""

import pytest

from payroll_pipeline.ingest.cleaning import Fix, clean_amount, clean_period, clean_pin, clean_row, clean_text
from payroll_pipeline.ingest.reader import COLUMNS, RawRow


@pytest.mark.parametrize(
	("raw", "expected"),
	[(" P625763863X ", "P625763863X"), ("a881836553q", "A881836553Q"), ("", ""), ("a 123", "A 123")],
)
def test_clean_pin_trims_and_uppercases_only(raw: str, expected: str) -> None:
	assert clean_pin(raw) == expected


@pytest.mark.parametrize(
	("raw", "expected"),
	[
		("KES 62,000", "62000"),  # the brief's example
		("Ksh 1,250,000.50", "1250000.50"),
		("kes62000", "62000"),
		("KSHS. 5,000", "5000"),
		(" 48000 ", "48000"),
		("62,00", "62,00"),  # commas not every three digits: left for validation to reject
		("1,2345", "1,2345"),
		("USD 100", "USD 100"),  # another currency is not ours to convert
		("abc", "abc"),
		("", ""),
	],
)
def test_clean_amount_drops_only_the_prefix_and_well_formed_commas(raw: str, expected: str) -> None:
	assert clean_amount(raw) == expected


@pytest.mark.parametrize(
	("raw", "expected"),
	[
		("Aug 2026", "2026-08"),  # the brief's examples
		("09/2026", "2026-09"),
		("2026-09", "2026-09"),
		("August 2026", "2026-08"),
		("sept 2026", "2026-09"),
		("Aug. 2026", "2026-08"),
		("9/2026", "2026-09"),
		("2026-9", "2026-09"),
		(" 2026-10 ", "2026-10"),
		("13/2026", "2026-13"),  # padded, not judged: validation rejects month 13
		("2026-13", "2026-13"),
		("Foo 2026", "Foo 2026"),  # not a month name: left as it is
		("2026/09", "2026/09"),  # not a recognised form: left as it is
		("", ""),
	],
)
def test_clean_period_rewrites_recognised_forms_as_year_month(raw: str, expected: str) -> None:
	assert clean_period(raw) == expected


def test_clean_text_tidies_spaces_but_keeps_case() -> None:
	assert clean_text("  MERCY   ACHIENG ") == "MERCY ACHIENG"


def _raw(**overrides: str) -> RawRow:
	fields = dict.fromkeys(COLUMNS, "x")
	fields.update(
		{"kra_pin": "A123456789B", "period": "2026-08", "gross_salary": "100", "full_name": "Ann", **overrides}
	)
	return RawRow(line_number=7, fields=fields)


def test_clean_row_records_each_change_with_its_rule() -> None:
	row = clean_row(_raw(kra_pin=" a123456789b", period="Aug 2026", gross_salary="KES 1,000"))

	assert row.kra_pin == "A123456789B"
	assert row.period == "2026-08"
	assert row.gross_salary == "1000"
	assert row.fixes == (
		Fix("kra_pin", " a123456789b", "A123456789B", "trim spaces and uppercase the PIN"),
		Fix("period", "Aug 2026", "2026-08", "rewrite the period as YYYY-MM"),
		Fix("gross_salary", "KES 1,000", "1000", "drop the currency prefix and thousands commas"),
	)


def test_a_clean_row_needs_no_fixes_and_keeps_its_line_and_shape() -> None:
	raw = RawRow(line_number=9, fields=_raw().fields, shape_problem="the row has 6 fields; expected 7")

	row = clean_row(raw)

	assert row.fixes == ()
	assert row.line_number == 9
	assert row.shape_problem == "the row has 6 fields; expected 7"
