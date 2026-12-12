"""Build the FastAPI app. `uv run payroll serve` starts it; interactive docs are at /docs."""

from fastapi import FastAPI

from payroll_pipeline import __version__
from payroll_pipeline.api.errors import install_error_handlers
from payroll_pipeline.api.log_privacy import protect_access_log
from payroll_pipeline.api.routers import employees, runs
from payroll_pipeline.rules import load_rules
from payroll_pipeline.settings import Settings, load_settings


def create_app(settings: Settings | None = None) -> FastAPI:
	"""Create the app. The tax rules load here, so a broken rules file stops start-up instead of a request.

	Args:
		settings: The settings to use; read from the environment when None (tests pass their own).
	"""
	settings = settings or load_settings()
	app = FastAPI(
		title="Etaxfiler payroll pipeline",
		version=__version__,
		description="Clean a payroll CSV, calculate PAYE, and read runs, exceptions and employee summaries.",
	)
	app.state.settings = settings
	app.state.rules = load_rules(settings.tax_rules_path)
	install_error_handlers(app)
	protect_access_log()  # request paths can carry a KRA PIN
	app.include_router(runs.router)
	app.include_router(employees.router)

	@app.get("/health", tags=["health"])
	def health() -> dict[str, str]:
		"""Liveness check for a server or a container."""
		return {"status": "ok", "version": __version__}

	return app
