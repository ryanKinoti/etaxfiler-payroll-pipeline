"""Read a payroll CSV into raw rows, each with the file line it starts on (D-0003).

Line numbers are what an editor shows: the header is line 1, so the first data row is line 2. A quoted field may
span several lines, which is why the line number comes from the CSV parser rather than from counting rows.
Nothing is cleaned or judged here; a row with the wrong number of fields is kept and flagged, never dropped.
"""

import csv
import io
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

COLUMNS = ("employee_id", "full_name", "kra_pin", "period", "gross_salary", "department", "payment_date")


class FileFormatError(ValueError):
	"""Raised when the file as a whole cannot be read as a payroll file (no rows can be trusted)."""


@dataclass(frozen=True)
class RawRow:
	"""One row exactly as it appears in the file.

	`fields` always holds every column (missing ones as ""); `shape_problem` says when the row had too many or too
	few fields, so validation can reject it with that reason.
	"""

	line_number: int
	fields: dict[str, str]
	shape_problem: str | None = None


def _check_header(header: list[str]) -> None:
	"""Accept the header only if it names exactly the expected columns, in any order and any case."""
	found = [name.strip().lower() for name in header]
	missing = [name for name in COLUMNS if name not in found]
	unknown = [name for name in found if name not in COLUMNS]
	if missing or unknown or len(found) != len(set(found)):
		raise FileFormatError(
			f"the header must name these columns once each: {', '.join(COLUMNS)}; "
			f"missing: {missing or 'none'}, unexpected: {unknown or 'none'}"
		)


def read_rows(text: str) -> Iterator[RawRow]:
	"""Yield every data row of a payroll CSV held in memory.

	Args:
		text: The whole file, already decoded.

	Yields:
		Each row with its starting line number. Blank lines are skipped: they hold no payroll data.

	Raises:
		FileFormatError: The file is empty or its header does not name the expected columns.
	"""
	reader = csv.reader(io.StringIO(text, newline=""))
	header = next(reader, None)
	if header is None:
		raise FileFormatError("the file is empty")
	_check_header(header)
	names = [name.strip().lower() for name in header]

	last_line = reader.line_num  # the line the header ended on
	for values in reader:
		start_line = last_line + 1
		last_line = reader.line_num
		if not any(value.strip() for value in values):
			continue
		shape_problem = None
		if len(values) != len(names):
			shape_problem = f"the row has {len(values)} fields; expected {len(names)}"
		padded = values + [""] * (len(names) - len(values))
		yield RawRow(line_number=start_line, fields=dict(zip(names, padded, strict=False)), shape_problem=shape_problem)


def decode(data: bytes) -> str:
	"""Turn the file's bytes into text: UTF-8, with or without a byte-order mark.

	Raises:
		FileFormatError: The bytes are not UTF-8 text.
	"""
	try:
		return data.decode("utf-8-sig")
	except UnicodeDecodeError as error:
		raise FileFormatError(f"the file is not UTF-8 text: {error.reason}") from error


def read_file(path: Path) -> list[RawRow]:
	"""Read a payroll CSV from disk.

	Raises:
		FileFormatError: The file cannot be decoded as UTF-8, is empty, or has the wrong header.
	"""
	return list(read_rows(decode(path.read_bytes())))
