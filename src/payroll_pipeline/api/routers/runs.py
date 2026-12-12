"""Runs: upload a file to start one, then read its counts, its exceptions and its log."""

import sqlite3
from typing import Annotated, Any

from fastapi import APIRouter, File, UploadFile, status

from payroll_pipeline.api.deps import Db, Rules
from payroll_pipeline.api.errors import ApiError
from payroll_pipeline.api.schemas import ErrorOut, ExceptionsOut, LogEntryOut, RunLogOut, RunOut
from payroll_pipeline.ingest.reader import decode
from payroll_pipeline.pipeline import run_payroll
from payroll_pipeline.storage import repository

router = APIRouter(prefix="/runs", tags=["runs"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # a payroll CSV is small; refuse anything bigger before reading it all
NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"model": ErrorOut, "description": "No run with that id"}}


def _run_out(row: sqlite3.Row) -> RunOut:
	"""Shape a stored run for the API (the brief calls duplicates "duplicates dropped")."""
	return RunOut(
		id=row["id"],
		file_name=row["file_name"],
		file_sha256=row["file_sha256"],
		started_at=row["started_at"],
		rows_read=row["rows_read"],
		loaded=row["loaded"],
		inserted=row["inserted"],
		unchanged=row["unchanged"],
		rejected=row["rejected"],
		duplicates_dropped=row["duplicates"],
		conflicts=row["conflicts"],
		conflict_groups=row["conflict_groups"],
		fixes=row["fixes"],
	)


def _existing_run(db: sqlite3.Connection, run_id: int) -> sqlite3.Row:
	"""Return the run, or raise a 404 in the shared error shape."""
	run = repository.get_run(db, run_id)
	if run is None:
		raise ApiError(404, "run_not_found", f"No run with id {run_id}.")
	return run


@router.post(
	"",
	status_code=status.HTTP_201_CREATED,
	responses={
		413: {"model": ErrorOut, "description": "The file is too large"},
		422: {"model": ErrorOut, "description": "The file is not a readable payroll CSV"},
	},
)
def create_run(db: Db, rules: Rules, file: Annotated[UploadFile, File(description="A payroll CSV")]) -> RunOut:
	"""Upload a payroll CSV and run the pipeline on it. Bad rows never fail the request: they become exceptions."""
	data = file.file.read(MAX_UPLOAD_BYTES + 1)
	if len(data) > MAX_UPLOAD_BYTES:
		raise ApiError(413, "file_too_large", f"The file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MiB.")
	result = run_payroll(db, decode(data), file.filename or "upload.csv", rules)
	return _run_out(_existing_run(db, result.run_id))


@router.get("")
def list_runs(db: Db) -> list[RunOut]:
	"""Every run, newest first."""
	return [_run_out(row) for row in repository.list_runs(db)]


@router.get("/{run_id}", responses=NOT_FOUND)
def get_run(run_id: int, db: Db) -> RunOut:
	"""A run's counts: rows read, loaded, rejected, duplicates dropped and conflicts."""
	return _run_out(_existing_run(db, run_id))


@router.get("/{run_id}/exceptions", responses=NOT_FOUND)
def get_exceptions(run_id: int, db: Db) -> ExceptionsOut:
	"""Every rejected or conflicting row of a run, with its file line number and reasons."""
	_existing_run(db, run_id)
	exceptions = repository.list_exceptions(db, run_id)
	return ExceptionsOut.model_validate({"run_id": run_id, "total": len(exceptions), "exceptions": exceptions})


@router.get("/{run_id}/log", responses=NOT_FOUND)
def get_log(run_id: int, db: Db) -> RunLogOut:
	"""What a run fixed by cleaning, and which repeats it dropped as duplicates."""
	_existing_run(db, run_id)
	entries = [
		LogEntryOut(
			kind=entry["kind"],
			line_number=entry["line_number"],
			detail={key: value for key, value in entry.items() if key not in ("kind", "line_number")},
		)
		for entry in repository.list_log(db, run_id)
	]
	return RunLogOut(run_id=run_id, entries=entries)
