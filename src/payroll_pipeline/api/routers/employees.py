"""Employees: one person's PAYE by month."""

from decimal import Decimal

from fastapi import APIRouter

from payroll_pipeline.api.deps import Db
from payroll_pipeline.api.errors import ApiError
from payroll_pipeline.api.schemas import EmployeeSummaryOut, ErrorOut, MonthOut
from payroll_pipeline.ingest.cleaning import clean_pin
from payroll_pipeline.ingest.validation import check_pin
from payroll_pipeline.storage import repository

router = APIRouter(prefix="/employees", tags=["employees"])


@router.get(
	"/{pin}/summary",
	responses={
		404: {"model": ErrorOut, "description": "No records for this PIN"},
		422: {"model": ErrorOut, "description": "Not a valid KRA PIN"},
	},
)
def employee_summary(pin: str, db: Db) -> EmployeeSummaryOut:
	"""PAYE by month for one employee, oldest month first. The PIN is cleaned the same way as file rows."""
	kra_pin = clean_pin(pin)
	if (problem := check_pin(kra_pin)) is not None:
		raise ApiError(422, "invalid_pin", problem)
	months = repository.employee_summary(db, kra_pin)
	if not months:
		raise ApiError(404, "employee_not_found", f"No stored records for KRA PIN {kra_pin}.")
	return EmployeeSummaryOut(
		kra_pin=kra_pin,
		months=[MonthOut(**{key: str(value) for key, value in month.items()}) for month in months],
		total_paye=str(sum((month["paye"] for month in months), Decimal("0.00"))),
	)
