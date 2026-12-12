"""Separate repeated rows from rows that disagree, without guessing which one is right (D-0003).

Valid rows are grouped by (KRA PIN, period), in file order:

- every row in the group has the same gross salary → keep the first, log the others as duplicates;
- the gross salaries differ → the whole group is a conflict for a person to resolve; none of it is loaded.

Only valid rows arrive here, so a rejected row can never be counted as a duplicate or a conflict.
"""

from dataclasses import dataclass, fields

from payroll_pipeline.ingest.validation import ValidRow


@dataclass(frozen=True)
class Duplicate:
	"""A repeat of an earlier row: same PIN, period and gross. Dropped, and logged with what else differed."""

	row: ValidRow
	first_line: int
	differences: tuple[str, ...]


@dataclass(frozen=True)
class ConflictGroup:
	"""Rows for one PIN and period whose gross salaries disagree. All are held back for review."""

	kra_pin: str
	period: str
	rows: tuple[ValidRow, ...]

	@property
	def reason(self) -> str:
		"""One sentence a reviewer can act on, naming every line and salary in the group."""
		parts = ", ".join(f"line {row.line_number}: {row.gross_salary}" for row in self.rows)
		return f"{self.kra_pin} {self.period} appears with different gross salaries ({parts}); not loaded"


@dataclass(frozen=True)
class DedupeResult:
	"""The three outcomes for valid rows. `unique` keeps file order: groups are met in the order of their first row."""

	unique: tuple[ValidRow, ...]
	duplicates: tuple[Duplicate, ...]
	conflicts: tuple[ConflictGroup, ...]


def _differences(first: ValidRow, repeat: ValidRow) -> tuple[str, ...]:
	"""Name the fields, other than the line number, where a repeat differs from the first row."""
	return tuple(
		field.name
		for field in fields(ValidRow)
		if field.name != "line_number" and getattr(first, field.name) != getattr(repeat, field.name)
	)


def dedupe(rows: list[ValidRow]) -> DedupeResult:
	"""Split valid rows into unique rows, duplicates and conflict groups.

	Args:
		rows: Valid rows in file order.

	Returns:
		The unique rows (first of each identical group), the dropped repeats, and the conflicting groups.
	"""
	groups: dict[tuple[str, str], list[ValidRow]] = {}
	for row in rows:
		groups.setdefault((row.kra_pin, row.period), []).append(row)

	unique: list[ValidRow] = []
	duplicates: list[Duplicate] = []
	conflicts: list[ConflictGroup] = []
	for (pin, period), group in groups.items():
		first = group[0]
		if len({row.gross_salary for row in group}) > 1:
			conflicts.append(ConflictGroup(kra_pin=pin, period=period, rows=tuple(group)))
			continue
		unique.append(first)
		duplicates.extend(
			Duplicate(row=row, first_line=first.line_number, differences=_differences(first, row)) for row in group[1:]
		)

	return DedupeResult(unique=tuple(unique), duplicates=tuple(duplicates), conflicts=tuple(conflicts))
