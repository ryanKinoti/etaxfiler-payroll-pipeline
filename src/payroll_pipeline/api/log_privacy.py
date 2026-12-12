"""Keep KRA PINs out of the web server's access log (PID Section 3).

Uvicorn logs every request line, and `/employees/{pin}/summary` carries a PIN in its path. This filter masks any
PIN-shaped text in a log record before it is written: P126478448V → P*********V.
"""

import logging
import re

PIN_LIKE = re.compile(r"\b([AP])\d{9}([A-Z])\b", re.IGNORECASE)


def mask_pins(text: str) -> str:
	"""Replace the nine digits of every KRA PIN in the text with asterisks."""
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
