"""Validation rejects with every reason and never guesses (D-0003)."""

from decimal import Decimal

import pytest

from payroll_pipeline.ingest.cleaning import CleanRow
from payroll_pipeline.ingest.validation import (
	RejectedRow,
	ValidRow,
	check_period,
	check_pin,
	parse_gross,
	validate_row,
)


@pytest.mark.parametrize("pin", ["A347712782A", "P698935572H", "A000000000Z"])
def test_valid_pins_pass(pin: str) -> None:
	assert check_pin(pin) is None


@pytest.mark.parametrize(
	("pin", "reason"),
	[
		("", "KRA PIN is missing"),
		("A12345678", "is not valid"),  # 8 digits, no final letter (sample line 4)
		("B1234567890C", "is not valid"),  # starts with B, 10 digits (sample line 24)
		("12345678901", "is not valid"),  # no letters (sample line 37)
		("B123456789C", "is not valid"),  # right length, wrong first letter: only A or P
		("A123456789", "is not valid"),  # no final letter
		("A123456789b", "is not valid"),  # lowercase final letter (cleaning uppercases before this)
		("A1234567890B", "is not valid"),  # 10 digits
		("A 23456789B", "is not valid"),
	],
)
def test_invalid_pins_are_rejected(pin: str, reason: str) -> None:
	result = check_pin(pin)

	assert result is not None
	assert reason in result


@pytest.mark.parametrize(
	("text", "expected"),
	[("62000", "62000"), ("0.01", "0.01"), ("48000.5", "48000.5"), ("100.500", "100.500")],
)
def test_usable_gross_values_parse_exactly(text: str, expected: str) -> None:
	assert parse_gross(text) == (Decimal(expected), None)


@pytest.mark.parametrize(
	("text", "reason"),
	[
		("", "gross salary is missing"),
		("abc", "gross salary 'abc' is not a number"),
		("62,00", "is not a number"),
		("1e5", "is not a number"),  # scientific notation is not a plain amount
		("NaN", "is not a number"),
		("Infinity", "is not a number"),
		("0", "gross salary 0 must be above zero"),
		("0.00", "must be above zero"),
		("-45000", "gross salary -45000 must be above zero"),
		("100.505", "has more than 2 decimal places"),
	],
)
def test_unusable_gross_values_are_rejected(text: str, reason: str) -> None:
	amount, result = parse_gross(text)

	assert amount is None
	assert result is not None
	assert reason in result


@pytest.mark.parametrize("period", ["2026-01", "2026-09", "2026-12"])
def test_months_of_the_tax_year_pass(period: str) -> None:
	assert check_period(period, 2026) is None


@pytest.mark.parametrize(
	("period", "reason"),
	[
		("", "period is missing"),
		("2026-13", "has month 13, which does not exist"),
		("2026-00", "has month 0, which does not exist"),
		("2027-01", "outside the 2026 tax year"),
		("2025-12", "outside the 2026 tax year"),
		("Foo 2026", "is not a recognised month"),
		("2026/09", "is not a recognised month"),
	],
)
def test_bad_periods_are_rejected(period: str, reason: str) -> None:
	result = check_period(period, 2026)

	assert result is not None
	assert reason in result


def _row(**overrides: str | None) -> CleanRow:
	values: dict[str, str | None] = {
		"employee_id": "E1",
		"full_name": "Ann",
		"kra_pin": "A123456789B",
		"period": "2026-08",
		"gross_salary": "48000",
		"department": "IT",
		"payment_date": "2026-08-28",
		"shape_problem": None,
	}
	values.update(overrides)
	return CleanRow(line_number=12, fixes=(), **values)  # type: ignore[arg-type]


def test_a_good_row_becomes_a_valid_row_with_a_decimal_gross() -> None:
	result = validate_row(_row(), 2026)

	assert isinstance(result, ValidRow)
	assert result.gross_salary == Decimal("48000")
	assert result.line_number == 12
	assert result.kra_pin == "A123456789B"


def test_a_row_with_several_problems_lists_every_reason() -> None:
	result = validate_row(_row(kra_pin="", gross_salary="abc", period="2027-01"), 2026)

	assert isinstance(result, RejectedRow)
	assert result.line_number == 12
	assert result.reasons == (
		"KRA PIN is missing",
		"gross salary 'abc' is not a number",
		"period 2027-01 is outside the 2026 tax year",
	)


def test_a_row_with_the_wrong_shape_is_rejected_even_if_its_values_look_fine() -> None:
	result = validate_row(_row(shape_problem="the row has 8 fields; expected 7"), 2026)

	assert isinstance(result, RejectedRow)
	assert result.reasons == ("the row has 8 fields; expected 7",)
