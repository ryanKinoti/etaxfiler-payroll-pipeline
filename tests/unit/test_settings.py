"""Settings come from environment variables, with safe defaults and clear errors."""

from pathlib import Path

import pytest

from payroll_pipeline.settings import SettingsError, load_settings


def test_defaults_apply_when_nothing_is_set() -> None:
	settings = load_settings({})

	assert settings.database_path == Path("var/payroll.db")
	assert settings.tax_rules_path == Path("config/tax_rules.toml")
	assert settings.gateway_url == "http://127.0.0.1:8099"
	assert settings.gateway_batch_size == 10
	assert settings.gateway_max_attempts == 5
	assert settings.gateway_timeout_seconds == 10.0
	assert settings.api_host == "127.0.0.1"
	assert settings.api_port == 8000


def test_values_from_the_environment_win() -> None:
	settings = load_settings(
		{
			"PAYROLL_DB_PATH": "/tmp/x.db",
			"GATEWAY_URL": "http://gateway:8099/",
			"GATEWAY_BATCH_SIZE": " 25 ",
			"GATEWAY_TIMEOUT_SECONDS": "2.5",
			"API_PORT": "9000",
		}
	)

	assert settings.database_path == Path("/tmp/x.db")
	assert settings.gateway_url == "http://gateway:8099"  # trailing slash removed
	assert settings.gateway_batch_size == 25
	assert settings.gateway_timeout_seconds == 2.5
	assert settings.api_port == 9000


@pytest.mark.parametrize(
	("name", "value", "message"),
	[
		("GATEWAY_BATCH_SIZE", "ten", "must be a whole number"),
		("GATEWAY_BATCH_SIZE", "0", "must be above zero"),
		("GATEWAY_MAX_ATTEMPTS", "-1", "must be above zero"),
		("GATEWAY_TIMEOUT_SECONDS", "soon", "must be a number"),
		("GATEWAY_TIMEOUT_SECONDS", "0", "must be above zero"),
		("API_PORT", "80.5", "must be a whole number"),
	],
)
def test_unusable_values_fail_with_the_variable_named(name: str, value: str, message: str) -> None:
	with pytest.raises(SettingsError, match=f"{name} {message}"):
		load_settings({name: value})
