"""Duplicates are dropped and logged; conflicts are held whole; nothing is guessed (D-0003)."""

from decimal import Decimal

from payroll_pipeline.ingest.dedupe import dedupe
from payroll_pipeline.ingest.validation import ValidRow


def _row(
	line: int, pin: str = "A123456789B", period: str = "2026-08", gross: str = "48000", name: str = "Ann"
) -> ValidRow:
	return ValidRow(
		line_number=line,
		employee_id="E1",
		full_name=name,
		kra_pin=pin,
		period=period,
		gross_salary=Decimal(gross),
		department="IT",
		payment_date="2026-08-28",
	)


def test_an_identical_repeat_keeps_the_first_and_logs_the_repeat() -> None:
	result = dedupe([_row(2), _row(9)])

	assert [row.line_number for row in result.unique] == [2]
	assert [(d.row.line_number, d.first_line, d.differences) for d in result.duplicates] == [(9, 2, ())]
	assert result.conflicts == ()


def test_the_same_gross_written_differently_is_still_a_duplicate() -> None:
	result = dedupe([_row(2, gross="35000"), _row(5, gross="35000.00")])

	assert len(result.unique) == 1
	assert len(result.duplicates) == 1


def test_a_repeat_with_another_name_is_a_duplicate_with_the_difference_noted() -> None:
	result = dedupe([_row(2, name="Ann"), _row(7, name="ANN")])

	assert result.duplicates[0].differences == ("full_name",)


def test_different_salaries_put_every_row_of_the_group_in_conflict() -> None:
	result = dedupe([_row(42, gross="85000"), _row(64, gross="93500")])

	assert result.unique == ()
	assert result.duplicates == ()
	(group,) = result.conflicts
	assert (group.kra_pin, group.period) == ("A123456789B", "2026-08")
	assert [row.line_number for row in group.rows] == [42, 64]
	assert group.reason == (
		"A123456789B 2026-08 appears with different gross salaries (line 42: 85000, line 64: 93500); not loaded"
	)


def test_identical_repeats_with_one_different_salary_make_the_whole_group_a_conflict() -> None:
	result = dedupe([_row(2, gross="100"), _row(3, gross="100"), _row(4, gross="200")])

	assert result.unique == ()
	assert result.duplicates == ()
	assert [row.line_number for row in result.conflicts[0].rows] == [2, 3, 4]


def test_other_periods_and_other_pins_are_separate_records_kept_in_file_order() -> None:
	rows = [_row(2), _row(3, period="2026-09"), _row(4, pin="P123456789C"), _row(5, period="2026-10")]

	result = dedupe(rows)

	assert [row.line_number for row in result.unique] == [2, 3, 4, 5]
	assert result.duplicates == ()
	assert result.conflicts == ()


def test_no_rows_give_nothing() -> None:
	result = dedupe([])

	assert (result.unique, result.duplicates, result.conflicts) == ((), (), ())
