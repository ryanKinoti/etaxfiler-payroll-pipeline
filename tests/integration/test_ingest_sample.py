"""The provided sample file, read → clean → validate. Expected lines come from the hand analysis of the file
(docs/research/0001-assessment-analysis.md, section 5), not from running the code."""

from pathlib import Path

from payroll_pipeline.ingest.cleaning import clean_row
from payroll_pipeline.ingest.reader import read_file
from payroll_pipeline.ingest.validation import RejectedRow, ValidRow, validate_row

SAMPLE = Path(__file__).resolve().parents[2] / "data" / "payroll_sample.csv"

EXPECTED_REJECTIONS = {
	4: "KRA PIN 'A12345678' is not valid",
	7: "gross salary -45000 must be above zero",
	10: "period 2026-13 has month 13",
	24: "KRA PIN 'B1234567890C' is not valid",
	27: "gross salary is missing",
	32: "period 2027-01 is outside the 2026 tax year",
	37: "KRA PIN '12345678901' is not valid",
	40: "gross salary 'abc' is not a number",
	46: "KRA PIN is missing",
	49: "period is missing",
	54: "gross salary 0 must be above zero",
}

EXPECTED_FIXES = {
	5: ("period", "Aug 2026", "2026-08"),
	6: ("gross_salary", "KES 62,000", "62000"),
	9: ("kra_pin", "a881836553q", "A881836553Q"),
	12: ("kra_pin", " P625763863X ", "P625763863X"),
	18: ("period", "09/2026", "2026-09"),
}


def _results() -> list[ValidRow | RejectedRow]:
	return [validate_row(clean_row(row), 2026) for row in read_file(SAMPLE)]


def test_all_64_rows_are_read_from_lines_2_to_65() -> None:
	assert [row.line_number for row in read_file(SAMPLE)] == list(range(2, 66))


def test_exactly_the_11_known_bad_rows_are_rejected_each_with_its_one_reason() -> None:
	rejected = {r.line_number: r.reasons for r in _results() if isinstance(r, RejectedRow)}

	assert sorted(rejected) == sorted(EXPECTED_REJECTIONS)
	for line, expected in EXPECTED_REJECTIONS.items():
		assert len(rejected[line]) == 1, f"line {line}: {rejected[line]}"
		assert expected in rejected[line][0], f"line {line}: {rejected[line]}"


def test_exactly_the_5_fixable_rows_are_fixed_and_logged() -> None:
	fixes = {
		row.line_number: [(fix.field, fix.before, fix.after) for fix in row.fixes]
		for row in map(clean_row, read_file(SAMPLE))
		if row.fixes
	}

	assert fixes == {line: [fix] for line, fix in EXPECTED_FIXES.items()}


def test_the_other_53_rows_are_valid() -> None:
	valid = [r for r in _results() if isinstance(r, ValidRow)]

	assert len(valid) == 53
