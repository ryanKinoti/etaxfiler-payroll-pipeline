"""The CLI starts and its commands are reachable by name."""

import pytest
import uvicorn
from typer.testing import CliRunner

from payroll_pipeline import __version__
from payroll_pipeline.cli import app

runner = CliRunner()


def test_version_prints_the_installed_version() -> None:
	result = runner.invoke(app, ["version"])

	assert result.exit_code == 0
	assert result.stdout.strip() == __version__


def test_no_arguments_shows_help() -> None:
	result = runner.invoke(app, [])

	assert "Usage" in result.output


def test_serve_starts_uvicorn_on_the_configured_address(monkeypatch: pytest.MonkeyPatch) -> None:
	calls: list[dict[str, object]] = []
	monkeypatch.setattr(uvicorn, "run", lambda app, **options: calls.append(options))
	monkeypatch.setenv("API_PORT", "8123")

	default = runner.invoke(app, ["serve"])
	chosen = runner.invoke(app, ["serve", "--host", "0.0.0.0", "--port", "9000"])

	assert (default.exit_code, chosen.exit_code) == (0, 0)
	assert calls == [{"host": "127.0.0.1", "port": 8123}, {"host": "0.0.0.0", "port": 9000}]
