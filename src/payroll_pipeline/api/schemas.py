"""The shapes the API returns. Money is always a string ("15503.60"): JSON numbers are floats to most clients."""

from pydantic import BaseModel


class ErrorOut(BaseModel):
	"""The shared error shape."""

	status: int
	code: str
	message: str


class RunOut(BaseModel):
	"""A run and its counts. rows_read = loaded + rejected + duplicates_dropped + conflicts."""

	id: int
	file_name: str
	file_sha256: str
	started_at: str
	rows_read: int
	loaded: int
	inserted: int
	unchanged: int
	rejected: int
	duplicates_dropped: int
	conflicts: int
	conflict_groups: int
	fixes: int


class ExceptionOut(BaseModel):
	"""A rejected or conflicting row, with its file line and every reason."""

	kind: str
	line_number: int
	kra_pin: str
	period: str
	reasons: list[str]
	row: dict[str, str]


class ExceptionsOut(BaseModel):
	"""Every exception of one run, in file order."""

	run_id: int
	total: int
	exceptions: list[ExceptionOut]


class LogEntryOut(BaseModel):
	"""A cleaning fix or a dropped duplicate."""

	kind: str
	line_number: int
	detail: dict[str, object]


class RunLogOut(BaseModel):
	"""What a run fixed and what it dropped as a duplicate, in file order."""

	run_id: int
	entries: list[LogEntryOut]


class SubmissionOut(BaseModel):
	"""What one submit did: batches sent, records accepted, rejected by the gateway, or failed to send."""

	run_id: int
	batches: int
	accepted: int
	rejected: int
	failed: int
	receipts: list[str]


class BatchProblemOut(BaseModel):
	"""A record in a batch that the gateway rejected, or that could not be sent."""

	kra_pin: str
	period: str
	outcome: str
	reason: str | None


class BatchOut(BaseModel):
	"""One batch sent to the gateway and its stored receipt."""

	id: int
	idempotency_key: str
	status: str
	attempts: int
	http_status: int | None
	receipt: str | None
	accepted: int
	rejected: int
	replayed: bool
	error: str | None
	submitted_at: str
	problems: list[BatchProblemOut]


class SubmissionsOut(BaseModel):
	"""Every batch a run has sent, oldest first."""

	run_id: int
	batches: list[BatchOut]


class MonthOut(BaseModel):
	"""One month of one employee's pay and tax."""

	period: str
	gross_salary: str
	nssf: str
	shif: str
	housing_levy: str
	taxable_pay: str
	tax_before_relief: str
	paye: str


class EmployeeSummaryOut(BaseModel):
	"""An employee's PAYE by month."""

	kra_pin: str
	months: list[MonthOut]
	total_paye: str
