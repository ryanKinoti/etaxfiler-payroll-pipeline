"""The CLI starts and its commands are reachable by name."""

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
