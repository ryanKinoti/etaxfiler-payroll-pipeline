"""Safe, logged fixes to raw text (D-0003). Cleaning never rejects: it only rewrites what is unambiguous.

Each function takes the raw text and returns the cleaned text. `clean_row` applies them all and records every change
as a `Fix`, so a run can show exactly what was altered and why. Anything that cannot be fixed safely is left as it is
for validation to reject with a reason.
"""

import re
from dataclasses import dataclass

from payroll_pipeline.ingest.reader import RawRow

MONTHS = {
	"jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3, "apr": 4, "april": 4, "may": 5,
	"jun": 6, "june": 6, "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
	"oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}  # fmt: skip

# Longest prefix first, or "KSHS" would match as "KSH" and leave the "S" behind.
_CURRENCY_PREFIX = re.compile(r"^(?:KSHS|KSH|KES)\.?\s*", re.IGNORECASE)
_THOUSANDS = re.compile(r"^-?\d{1,3}(?:,\d{3})+(?:\.\d+)?$")
_YEAR_MONTH = re.compile(r"^(\d{4})-(\d{1,2})$")
_MONTH_SLASH_YEAR = re.compile(r"^(\d{1,2})/(\d{4})$")
_MONTH_NAME_YEAR = re.compile(r"^([A-Za-z]+)\.?\s+(\d{4})$")


def clean_text(raw: str) -> str:
	"""Trim the ends and collapse runs of spaces inside: '  Mercy   Achieng ' → 'Mercy Achieng'. Case is kept."""
	return " ".join(raw.split())


def clean_pin(raw: str) -> str:
	"""Trim and uppercase a KRA PIN: ' a881836553q ' → 'A881836553Q'."""
	return raw.strip().upper()


def clean_amount(raw: str) -> str:
	"""Drop a KES/Ksh prefix and well-formed thousands commas: 'KES 62,000' → '62000'.

	Commas are removed only when they sit every three digits; '62,00' is left alone for validation to reject.
	"""
	text = _CURRENCY_PREFIX.sub("", raw.strip())
	if _THOUSANDS.match(text):
		text = text.replace(",", "")
	return text


def clean_period(raw: str) -> str:
	"""Rewrite a recognised month format as YYYY-MM: 'Aug 2026', 'August 2026', '09/2026', '9/2026', '2026-9'.

	The month number is padded but not checked: '13/2026' becomes '2026-13', which validation rejects.
	Unrecognised text is returned trimmed and otherwise unchanged.
	"""
	text = raw.strip()
	if match := _YEAR_MONTH.match(text):
		year, month = int(match[1]), int(match[2])
	elif match := _MONTH_SLASH_YEAR.match(text):
		month, year = int(match[1]), int(match[2])
	elif (match := _MONTH_NAME_YEAR.match(text)) and match[1].lower() in MONTHS:
		month, year = MONTHS[match[1].lower()], int(match[2])
	else:
		return text
	return f"{year:04d}-{month:02d}"


@dataclass(frozen=True)
class Fix:
	"""One change made by cleaning: which field, what it was, what it became, and the rule that did it."""

	field: str
	before: str
	after: str
	rule: str


@dataclass(frozen=True)
class CleanRow:
	"""A row after cleaning. Values are still text: validation turns them into checked types."""

	line_number: int
	employee_id: str
	full_name: str
	kra_pin: str
	period: str
	gross_salary: str
	department: str
	payment_date: str
	fixes: tuple[Fix, ...]
	shape_problem: str | None


_RULES = {
	"employee_id": (clean_text, "tidy spaces"),
	"full_name": (clean_text, "tidy spaces"),
	"kra_pin": (clean_pin, "trim spaces and uppercase the PIN"),
	"period": (clean_period, "rewrite the period as YYYY-MM"),
	"gross_salary": (clean_amount, "drop the currency prefix and thousands commas"),
	"department": (clean_text, "tidy spaces"),
	"payment_date": (clean_text, "tidy spaces"),
}


def clean_row(row: RawRow) -> CleanRow:
	"""Clean every field of a raw row and record each change as a `Fix`."""
	values: dict[str, str] = {}
	fixes: list[Fix] = []
	for field, (clean, rule) in _RULES.items():
		before = row.fields.get(field, "")
		after = clean(before)
		values[field] = after
		if after != before:
			fixes.append(Fix(field=field, before=before, after=after, rule=rule))
	return CleanRow(line_number=row.line_number, fixes=tuple(fixes), shape_problem=row.shape_problem, **values)
