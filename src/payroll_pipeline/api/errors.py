"""One error shape for every failure: {"status": 404, "code": "run_not_found", "message": "No run with id 7."}."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from payroll_pipeline.ingest.reader import FileFormatError


class ApiError(Exception):
	"""A business error the API reports on purpose: a status, a stable code for programs, a message for people."""

	def __init__(self, status: int, code: str, message: str) -> None:
		super().__init__(message)
		self.status = status
		self.code = code
		self.message = message


def error_response(status: int, code: str, message: str) -> JSONResponse:
	"""Build the shared error body."""
	return JSONResponse(status_code=status, content={"status": status, "code": code, "message": message})


async def _api_error(_: Request, error: Exception) -> JSONResponse:
	assert isinstance(error, ApiError)
	return error_response(error.status, error.code, error.message)


async def _file_format_error(_: Request, error: Exception) -> JSONResponse:
	return error_response(422, "invalid_file", f"The file cannot be read as a payroll file: {error}")


async def _validation_error(_: Request, error: Exception) -> JSONResponse:
	assert isinstance(error, RequestValidationError)
	first = error.errors()[0]
	where = ".".join(str(part) for part in first.get("loc", ()))
	return error_response(422, "invalid_request", f"{where}: {first.get('msg', 'invalid value')}")


async def _http_error(_: Request, error: Exception) -> JSONResponse:
	assert isinstance(error, StarletteHTTPException)
	codes = {404: "not_found", 405: "method_not_allowed"}
	return error_response(error.status_code, codes.get(error.status_code, "http_error"), str(error.detail))


def install_error_handlers(app: FastAPI) -> None:
	"""Route every kind of failure through the shared shape."""
	app.add_exception_handler(ApiError, _api_error)
	app.add_exception_handler(FileFormatError, _file_format_error)
	app.add_exception_handler(RequestValidationError, _validation_error)
	app.add_exception_handler(StarletteHTTPException, _http_error)
