"""Keep KRA PINs out of the web server's access log (PID Section 3).

Uvicorn logs every request line, and `/employees/{pin}/summary` carries a PIN in its path. This filter masks, before
a log record is written, whatever sits in that PIN position (valid or not: a real PIN typed with a digit missing is
still personal data) and any PIN-shaped text elsewhere: P126478448V → P*********V, BADPIN → B****N.
"""

import logging
import re

PIN_LIKE = re.compile(r"\b([AP])\d{9}([A-Z])\b", re.IGNORECASE)
EMPLOYEE_PATH = re.compile(r"(/employees/)([^/?#\s\"]+)")


def mask_value(value: str) -> str:
	"""Keep the first and last character and star the rest; a value of two characters or fewer is all stars."""
	if len(value) <= 2:
		return "*" * len(value)
	return f"{value[0]}{'*' * (len(value) - 2)}{value[-1]}"


def mask_pins(text: str) -> str:
	"""Mask the PIN position of every `/employees/...` path, then the digits of any other KRA PIN in the text."""
	text = EMPLOYEE_PATH.sub(lambda match: f"{match[1]}{mask_value(match[2])}", text)
	return PIN_LIKE.sub(lambda match: f"{match[1]}{'*' * 9}{match[2]}", text)


class PinMaskingFilter(logging.Filter):
	"""A logging filter that masks PINs in the message and in its arguments; it never drops a record."""

	def filter(self, record: logging.LogRecord) -> bool:
		record.msg = mask_pins(str(record.msg))
		if isinstance(record.args, tuple):
			record.args = tuple(mask_pins(arg) if isinstance(arg, str) else arg for arg in record.args)
		return True


def protect_access_log() -> None:
	"""Attach the filter to uvicorn's access logger once, however many apps are created."""
	access = logging.getLogger("uvicorn.access")
	if not any(isinstance(existing, PinMaskingFilter) for existing in access.filters):
		access.addFilter(PinMaskingFilter())
