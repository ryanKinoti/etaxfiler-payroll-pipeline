"""Decide whether a cleaned row can be taxed, and if not, say every reason why (D-0003).

Each rule is one function that returns a reason, or None when the value is fine. `validate_row` runs them all, so a
row with three problems is rejected with three reasons, not one. A row is never fixed here and never guessed at.
"""

import re
from dataclasses import dataclass
from decimal import Decimal

from payroll_pipeline.ingest.cleaning import CleanRow

CENT = Decimal("0.01")
KRA_PIN = re.compile(r"^[AP]\d{9}[A-Z]$")
_PLAIN_NUMBER = re.compile(r"^-?\d+(?:\.\d+)?$")
_PERIOD = re.compile(r"^(\d{4})-(\d{2})$")


def check_pin(pin: str) -> str | None:
	"""A KRA PIN is A or P, then 9 digits, then a capital letter: A123456789B."""
	if not pin:
		return "KRA PIN is missing"
	if not KRA_PIN.match(pin):
		return f"KRA PIN {pin!r} is not valid: expected A or P, 9 digits, then a capital letter"
	return None


def parse_gross(text: str) -> tuple[Decimal | None, str | None]:
	"""Turn the gross salary into a Decimal above zero with at most 2 decimal places.

	Returns:
		(amount, None) when usable, or (None, reason) when not.
	"""
	if not text:
		return None, "gross salary is missing"
	if not _PLAIN_NUMBER.match(text):
		return None, f"gross salary {text!r} is not a number"
	amount = Decimal(text)
	if amount <= 0:
		return None, f"gross salary {text} must be above zero"
	if amount != amount.quantize(CENT):  # 100.505 is not a whole number of cents; 100.500 is
		return None, f"gross salary {text} has more than 2 decimal places"
	return amount, None


def check_period(period: str, tax_year: int) -> str | None:
	"""A period is YYYY-MM, a real month, inside the tax year."""
	if not period:
		return "period is missing"
	match = _PERIOD.match(period)
	if not match:
		return f"period {period!r} is not a recognised month (expected forms like 2026-09, 09/2026 or Sep 2026)"
	year, month = int(match[1]), int(match[2])
	if not 1 <= month <= 12:
		return f"period {period} has month {month}, which does not exist"
	if year != tax_year:
		return f"period {period} is outside the {tax_year} tax year"
	return None


@dataclass(frozen=True)
class ValidRow:
	"""A row that passed every rule, with its values as checked types."""

	line_number: int
	employee_id: str
	full_name: str
	kra_pin: str
	period: str
	gross_salary: Decimal
	department: str
	payment_date: str


@dataclass(frozen=True)
class RejectedRow:
	"""A row that failed one or more rules, kept with every reason."""

	line_number: int
	reasons: tuple[str, ...]
	row: CleanRow


def validate_row(row: CleanRow, tax_year: int) -> ValidRow | RejectedRow:
	"""Run every rule on a cleaned row.

	Args:
		row: The cleaned row.
		tax_year: The only year a period may fall in (from the tax rules).

	Returns:
		A `ValidRow` when every rule passes, otherwise a `RejectedRow` listing every reason.
	"""
	gross, gross_reason = parse_gross(row.gross_salary)
	reasons = [
		reason
		for reason in (
			row.shape_problem,
			check_pin(row.kra_pin),
			gross_reason,
			check_period(row.period, tax_year),
		)
		if reason is not None
	]
	if reasons or gross is None:
		return RejectedRow(line_number=row.line_number, reasons=tuple(reasons), row=row)
	return ValidRow(
		line_number=row.line_number,
		employee_id=row.employee_id,
		full_name=row.full_name,
		kra_pin=row.kra_pin,
		period=row.period,
		gross_salary=gross,
		department=row.department,
		payment_date=row.payment_date,
	)
