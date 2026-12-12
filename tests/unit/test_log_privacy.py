"""PINs never reach the web server's access log (PID Section 3)."""

import logging

import pytest

from payroll_pipeline.api.log_privacy import PinMaskingFilter, mask_pins, protect_access_log


@pytest.mark.parametrize(
	("text", "expected"),
	[
		("GET /employees/P126478448V/summary", "GET /employees/P*********V/summary"),
		("GET /employees/p126478448v/summary", "GET /employees/p*********v/summary"),
		("A347712782A and P698935572H", "A*********A and P*********H"),
		("GET /runs/12/exceptions", "GET /runs/12/exceptions"),  # nothing PIN-shaped
		("B123456789C", "B123456789C"),  # not a KRA PIN shape
		# Whatever sits where the PIN goes in the path is masked, valid or not: a real PIN typed with one digit
		# missing is still personal data.
		("GET /employees/P12647844V/summary", "GET /employees/P********V/summary"),
		("GET /employees/BADPIN/summary", "GET /employees/B****N/summary"),
		("GET /employees/AB/summary", "GET /employees/**/summary"),
		("GET /employees/P126478448V/summary?x=1", "GET /employees/P*********V/summary?x=1"),
	],
)
def test_mask_pins(text: str, expected: str) -> None:
	assert mask_pins(text) == expected


def test_the_filter_masks_the_access_log_arguments_and_keeps_the_record() -> None:
	# The shape uvicorn uses: '%s - "%s %s HTTP/%s" %d'
	record = logging.LogRecord(
		"uvicorn.access", logging.INFO, __file__, 1, '%s - "%s %s HTTP/%s" %d',
		("127.0.0.1:5000", "GET", "/employees/P126478448V/summary", "1.1", 200), None,
	)  # fmt: skip

	assert PinMaskingFilter().filter(record) is True
	assert record.getMessage() == '127.0.0.1:5000 - "GET /employees/P*********V/summary HTTP/1.1" 200'


def test_the_filter_is_attached_once_however_many_apps_start() -> None:
	protect_access_log()
	protect_access_log()

	access = logging.getLogger("uvicorn.access")
	assert sum(isinstance(existing, PinMaskingFilter) for existing in access.filters) == 1


def test_a_record_without_arguments_is_masked_in_its_message() -> None:
	record = logging.LogRecord("uvicorn.access", logging.INFO, __file__, 1, "lookup P126478448V", None, None)

	assert PinMaskingFilter().filter(record) is True
	assert record.getMessage() == "lookup P*********V"
