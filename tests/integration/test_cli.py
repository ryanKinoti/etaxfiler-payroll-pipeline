"""The command line, end to end, on a temporary database and a fake gateway."""

import io
import json
import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from payroll_pipeline import cli
from payroll_pipeline.cli import app
from payroll_pipeline.settings import Settings
from tests.fakes import FakeGateway, fake_client

REPO = Path(__file__).resolve().parents[2]
SAMPLE = REPO / "data" / "payroll_sample.csv"


@pytest.fixture
def runner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, gateway: FakeGateway) -> CliRunner:
	monkeypatch.setenv("PAYROLL_DB_PATH", str(tmp_path / "payroll.db"))
	monkeypatch.setenv("TAX_RULES_PATH", str(REPO / "config" / "tax_rules.toml"))
	monkeypatch.setenv("COLUMNS", "200")  # wide tables, so long reasons are not wrapped in the output
	monkeypatch.setattr(cli, "make_gateway", lambda _settings: fake_client(gateway))
	return CliRunner()


def _ok(runner: CliRunner, *args: str) -> str:
	result = runner.invoke(app, list(args))
	assert result.exit_code == 0, result.output
	return result.output


def _fails(runner: CliRunner, *args: str) -> str:
	result = runner.invoke(app, list(args))
	assert result.exit_code == 1, result.output
	return result.output


def test_run_prints_the_counts(runner: CliRunner) -> None:
	output = _ok(runner, "run", str(SAMPLE))

	for label, value in [("Rows read", 64), ("Loaded", 47), ("Rejected", 11), ("Duplicates dropped", 2)]:
		assert f"{label}" in output and f"{value}" in output
	assert "payroll exceptions 1" in output


def test_run_with_submit_files_the_records(runner: CliRunner) -> None:
	output = _ok(runner, "run", str(SAMPLE), "--submit")

	assert "Filed run 1: 5 batch(es), 47 accepted, 0 rejected by the gateway, 0 not sent." in output


def test_submit_files_once_then_finds_nothing_left(runner: CliRunner) -> None:
	_ok(runner, "run", str(SAMPLE))

	assert "47 accepted" in _ok(runner, "submit", "1")
	assert "0 batch(es)" in _ok(runner, "submit", "1")


def test_a_rejection_by_the_gateway_is_shown_in_yellow_terms(runner: CliRunner, gateway: FakeGateway) -> None:
	gateway.reject_pin = "P126478448V"

	assert "45 accepted, 2 rejected by the gateway" in _ok(runner, "run", str(SAMPLE), "--submit")


def test_runs_lists_runs_newest_first(runner: CliRunner) -> None:
	assert "No runs yet" in _ok(runner, "runs")
	_ok(runner, "run", str(SAMPLE))
	_ok(runner, "run", str(SAMPLE))

	output = _ok(runner, "runs")

	assert re.findall(r"^\W*(\d+)\W+payroll_sample\.csv", output, flags=re.MULTILINE) == ["2", "1"]


def test_exceptions_lists_every_line_and_reason(runner: CliRunner) -> None:
	_ok(runner, "run", str(SAMPLE))

	output = _ok(runner, "exceptions", "1")

	assert "15 exception(s)" in output
	assert "gross salary -45000 must be above zero" in output
	assert "conflict" in output


def test_employee_shows_paye_by_month_and_the_total(runner: CliRunner) -> None:
	_ok(runner, "run", str(SAMPLE))

	output = _ok(runner, "employee", " p126478448v ")

	assert output.count("15503.60") == 2
	assert "Total PAYE: 31007.20" in output


@pytest.mark.parametrize("args", [["runs"], ["exceptions", "1"], ["employee", "P126478448V"]])
def test_a_narrow_terminal_wraps_tables_and_hides_nothing(
	runner: CliRunner, monkeypatch: pytest.MonkeyPatch, args: list[str]
) -> None:
	# An 80-column terminal is too narrow for these tables. A cell that does not fit must wrap onto the next line,
	# never be cut short with Rich's ellipsis character: that hides data.
	_ok(runner, "run", str(SAMPLE))
	monkeypatch.setenv("COLUMNS", "80")

	output = _ok(runner, *args)

	assert "…" not in output, [line for line in output.splitlines() if "…" in line]


def test_report_prints_or_saves_the_markdown(runner: CliRunner, tmp_path: Path) -> None:
	_ok(runner, "run", str(SAMPLE))

	assert "# Data-quality report - run 1" in _ok(runner, "report", "1")
	target = tmp_path / "reports" / "run-1.md"
	_ok(runner, "report", "1", "--output", str(target))
	assert "every row is accounted for" in target.read_text(encoding="utf-8")


def test_export_writes_the_run_output_files(runner: CliRunner, tmp_path: Path) -> None:
	_ok(runner, "run", str(SAMPLE), "--submit")
	folder = tmp_path / "sample-run"

	_ok(runner, "export", "1", "--to", str(folder))

	assert sorted(path.name for path in folder.iterdir()) == [
		"exceptions.json", "log.json", "report.md", "run.json", "submissions.json",
	]  # fmt: skip
	run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
	assert (run["rows_read"], run["loaded"], run["rejected"], run["duplicates"], run["conflicts"]) == (64, 47, 11, 2, 4)
	assert len(json.loads((folder / "exceptions.json").read_text(encoding="utf-8"))) == 15
	assert len(json.loads((folder / "submissions.json").read_text(encoding="utf-8"))) == 5


@pytest.mark.parametrize(
	("args", "message"),
	[
		(["run", "no/such/file.csv"], "No such file"),
		(["submit", "9"], "No run with id 9."),
		(["exceptions", "9"], "No run with id 9."),
		(["report", "9"], "No run with id 9."),
		(["export", "9"], "No run with id 9."),
		(["employee", "A12345678"], "is not valid"),
		(["employee", "A000000000Z"], "No stored records for KRA PIN A000000000Z."),
	],
)
def test_bad_input_exits_with_a_message(runner: CliRunner, args: list[str], message: str) -> None:
	assert message in _fails(runner, *args)


def test_a_file_with_the_wrong_header_is_refused(runner: CliRunner, tmp_path: Path) -> None:
	bad = tmp_path / "bad.csv"
	bad.write_text("name,salary\nAnn,100\n", encoding="utf-8")

	assert "cannot be read as a payroll file" in _fails(runner, "run", str(bad))


def test_the_real_gateway_client_comes_from_the_settings() -> None:
	settings = Settings(
		database_path=Path("x.db"),
		tax_rules_path=Path("rules.toml"),
		gateway_url="http://gateway.test:9",
		gateway_batch_size=10,
		gateway_max_attempts=3,
		gateway_timeout_seconds=2.0,
		api_host="127.0.0.1",
		api_port=8000,
	)

	client = cli.make_gateway(settings)

	assert (client.url, client.max_attempts) == ("http://gateway.test:9/v1/returns/batch", 3)
	client.close()


def test_a_stream_that_cannot_be_reconfigured_is_left_alone(monkeypatch: pytest.MonkeyPatch) -> None:
	plain = io.StringIO()
	monkeypatch.setattr("sys.stdout", plain)

	cli.main()

	assert plain.getvalue() == ""
