"""Runtime settings, read once from environment variables.

Every setting has a safe default so the project runs with no configuration at all.
The names and meanings are listed in `.env.example`; this project has no secrets.
"""

import os
from dataclasses import dataclass
from pathlib import Path


class SettingsError(ValueError):
	"""Raised when an environment variable holds a value the program cannot use."""


@dataclass(frozen=True)
class Settings:
	"""Everything the pipeline, API and gateway client need to know about their surroundings."""

	database_path: Path
	tax_rules_path: Path
	gateway_url: str
	gateway_batch_size: int
	gateway_max_attempts: int
	gateway_timeout_seconds: float
	api_host: str
	api_port: int


def _positive_int(env: dict[str, str], name: str, default: int) -> int:
	"""Read a whole number above zero, or fail with a message that names the variable."""
	raw = env.get(name, str(default)).strip()
	try:
		value = int(raw)
	except ValueError as error:
		raise SettingsError(f"{name} must be a whole number, got {raw!r}") from error
	if value <= 0:
		raise SettingsError(f"{name} must be above zero, got {value}")
	return value


def _positive_float(env: dict[str, str], name: str, default: float) -> float:
	"""Read a number of seconds above zero, or fail with a message that names the variable."""
	raw = env.get(name, str(default)).strip()
	try:
		value = float(raw)
	except ValueError as error:
		raise SettingsError(f"{name} must be a number, got {raw!r}") from error
	if value <= 0:
		raise SettingsError(f"{name} must be above zero, got {value}")
	return value


def load_settings(env: dict[str, str] | None = None) -> Settings:
	"""Build the settings from the environment.

	Args:
		env: The variables to read; the process environment when None (tests pass their own).

	Returns:
		The settings, with defaults filled in.

	Raises:
		SettingsError: A variable is set to a value that cannot be used.
	"""
	source = dict(os.environ) if env is None else env
	return Settings(
		database_path=Path(source.get("PAYROLL_DB_PATH", "var/payroll.db")),
		tax_rules_path=Path(source.get("TAX_RULES_PATH", "config/tax_rules.toml")),
		gateway_url=source.get("GATEWAY_URL", "http://127.0.0.1:8099").rstrip("/"),
		gateway_batch_size=_positive_int(source, "GATEWAY_BATCH_SIZE", 10),
		gateway_max_attempts=_positive_int(source, "GATEWAY_MAX_ATTEMPTS", 5),
		gateway_timeout_seconds=_positive_float(source, "GATEWAY_TIMEOUT_SECONDS", 10.0),
		api_host=source.get("API_HOST", "127.0.0.1"),
		api_port=_positive_int(source, "API_PORT", 8000),
	)
