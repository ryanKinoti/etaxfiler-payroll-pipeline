"""Command-line interface: `uv run payroll --help`.

Every command opens the database from the settings, calls the same functions the API uses, and prints the result
as a table (D-0001). Nothing here decides anything about payroll or tax.
"""

import io
import json
import sqlite3
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated, Any

import typer
import uvicorn
from rich.console import Console
from rich.table import Table

from payroll_pipeline import __version__
from payroll_pipeline.api.main import create_app
from payroll_pipeline.gateway.client import GatewayClient
from payroll_pipeline.gateway.submitter import SubmissionResult, submit_run
from payroll_pipeline.ingest.cleaning import clean_pin
from payroll_pipeline.ingest.reader import FileFormatError
from payroll_pipeline.ingest.validation import check_pin
from payroll_pipeline.pipeline import run_file
from payroll_pipeline.report import render_report
from payroll_pipeline.rules import load_rules
from payroll_pipeline.settings import Settings, load_settings
from payroll_pipeline.storage import repository
from payroll_pipeline.storage.db import connect

app = typer.Typer(help="Clean a payroll file, calculate PAYE and file it with the tax gateway.", no_args_is_help=True)
console = Console()

COUNT_LABELS = {
	"rows_read": "Rows read",
	"loaded": "Loaded",
	"inserted": "  new",
	"unchanged": "  already stored, unchanged",
	"rejected": "Rejected",
	"duplicates": "Duplicates dropped",
	"conflicts": "Conflicts (rows)",
	"conflict_groups": "Conflicts (groups)",
	"fixes": "Fixes",
}


def fail(message: str) -> typer.Exit:
	"""Print a message in red and return the exit to raise (exit code 1)."""
	console.print(f"[red]{message}[/red]")
	return typer.Exit(code=1)


@contextmanager
def database(settings: Settings) -> Iterator[sqlite3.Connection]:
	"""The configured database, closed afterwards."""
	connection = connect(settings.database_path)
	try:
		yield connection
	finally:
		connection.close()


def make_gateway(settings: Settings) -> GatewayClient:
	"""The gateway client from the settings (tests replace this function)."""
	return GatewayClient(
		settings.gateway_url,
		max_attempts=settings.gateway_max_attempts,
		timeout_seconds=settings.gateway_timeout_seconds,
	)


def existing_run(connection: sqlite3.Connection, run_id: int) -> sqlite3.Row:
	"""The run, or exit with a message."""
	run = repository.get_run(connection, run_id)
	if run is None:
		raise fail(f"No run with id {run_id}.")
	return run


def make_table(*headers: str, title: str | None = None) -> Table:
	"""A table whose cells wrap onto the next line in a narrow terminal, instead of being cut short."""
	table = Table(title=title)
	for header in headers:
		table.add_column(header, overflow="fold")
	return table


def print_counts(run: sqlite3.Row) -> None:
	"""The run's counts as a two-column table."""
	table = Table(title=f"Run {run['id']} - {run['file_name']}", show_header=False)
	for column, label in COUNT_LABELS.items():
		table.add_row(label, str(run[column]))
	console.print(table)


def print_submission(result: SubmissionResult) -> None:
	"""One line on what a submit did."""
	colour = "green" if result.failed == 0 and result.rejected == 0 else "yellow"
	console.print(
		f"[{colour}]Filed run {result.run_id}: {result.batches} batch(es), {result.accepted} accepted, "
		f"{result.rejected} rejected by the gateway, {result.failed} not sent.[/{colour}]"
	)


@app.callback()
def main() -> None:
	"""Group the commands, so each is called by name (`payroll version`)."""
	# A Windows console may not be able to show every character in the data (an accented name): replace such a
	# character instead of crashing the command.
	for stream in (sys.stdout, sys.stderr):
		if isinstance(stream, io.TextIOWrapper):
			stream.reconfigure(errors="replace")


@app.command()
def version() -> None:
	"""Print the installed version."""
	typer.echo(__version__)


@app.command()
def run(
	file: Annotated[Path, typer.Argument(help="The payroll CSV to process.")],
	submit: Annotated[
		bool, typer.Option("--submit", help="File the clean records with the gateway afterwards.")
	] = False,
) -> None:
	"""Run the pipeline on a payroll CSV and print its counts."""
	settings = load_settings()
	if not file.is_file():
		raise fail(f"No such file: {file}")
	with database(settings) as connection:
		try:
			result = run_file(connection, file, load_rules(settings.tax_rules_path))
		except FileFormatError as error:
			raise fail(f"The file cannot be read as a payroll file: {error}") from error
		print_counts(existing_run(connection, result.run_id))
		console.print(f"Exceptions: `payroll exceptions {result.run_id}` | report: `payroll report {result.run_id}`")
		if submit:
			client = make_gateway(settings)
			try:
				print_submission(submit_run(connection, result.run_id, client, settings.gateway_batch_size))
			finally:
				client.close()


@app.command()
def submit(run_id: Annotated[int, typer.Argument(help="The run to file.")]) -> None:
	"""File a run's records not yet accepted with the gateway."""
	settings = load_settings()
	with database(settings) as connection:
		existing_run(connection, run_id)
		client = make_gateway(settings)
		try:
			print_submission(submit_run(connection, run_id, client, settings.gateway_batch_size))
		finally:
			client.close()


@app.command()
def runs() -> None:
	"""List every run, newest first."""
	with database(load_settings()) as connection:
		rows = repository.list_runs(connection)
	if not rows:
		console.print("No runs yet. Start one with `payroll run <file>`.")
		return
	table = make_table("Run", "File", "Started", "Read", "Loaded", "Rejected", "Duplicates", "Conflicts")
	for row in rows:
		table.add_row(
			str(row["id"]), row["file_name"], row["started_at"], str(row["rows_read"]), str(row["loaded"]),
			str(row["rejected"]), str(row["duplicates"]), str(row["conflicts"]),
		)  # fmt: skip
	console.print(table)


@app.command()
def exceptions(run_id: Annotated[int, typer.Argument(help="The run to show.")]) -> None:
	"""Show every rejected or conflicting row of a run, with its line number and reasons."""
	with database(load_settings()) as connection:
		existing_run(connection, run_id)
		found = repository.list_exceptions(connection, run_id)
	table = make_table("Line", "Kind", "KRA PIN", "Period", "Reasons", title=f"Run {run_id}: {len(found)} exception(s)")
	for item in found:
		table.add_row(
			str(item["line_number"]), item["kind"], item["kra_pin"], item["period"], "\n".join(item["reasons"])
		)
	console.print(table)


@app.command()
def employee(pin: Annotated[str, typer.Argument(help="The employee's KRA PIN.")]) -> None:
	"""Show one employee's PAYE by month."""
	kra_pin = clean_pin(pin)
	if (problem := check_pin(kra_pin)) is not None:
		raise fail(problem)
	with database(load_settings()) as connection:
		months = repository.employee_summary(connection, kra_pin)
	if not months:
		raise fail(f"No stored records for KRA PIN {kra_pin}.")
	table = make_table("Period", "Gross", "NSSF", "SHIF", "Housing levy", "Taxable", "PAYE", title=kra_pin)
	for month in months:
		table.add_row(
			month["period"],
			*(str(month[key]) for key in ("gross_salary", "nssf", "shif", "housing_levy", "taxable_pay", "paye")),
		)
	console.print(table)
	console.print(f"Total PAYE: {sum(month['paye'] for month in months)}")


@app.command()
def report(
	run_id: Annotated[int, typer.Argument(help="The run to report on.")],
	output: Annotated[Path | None, typer.Option(help="Write the report to this file instead of printing it.")] = None,
) -> None:
	"""Print (or save) a run's Markdown data-quality report."""
	with database(load_settings()) as connection:
		text = render_report(connection, run_id)
	if text is None:
		raise fail(f"No run with id {run_id}.")
	if output is None:
		typer.echo(text)
	else:
		output.parent.mkdir(parents=True, exist_ok=True)
		output.write_text(text, encoding="utf-8", newline="\n")
		console.print(f"Report written to {output}")


@app.command()
def export(
	run_id: Annotated[int, typer.Argument(help="The run to export.")],
	to: Annotated[Path, typer.Option(help="The folder to write into.")] = Path("output/sample-run"),
) -> None:
	"""Save a run's counts, exceptions, log, submissions and report as files (the brief's saved run output)."""
	with database(load_settings()) as connection:
		run_row = existing_run(connection, run_id)
		files: dict[str, Any] = {
			"run.json": {key: run_row[key] for key in run_row.keys()},  # noqa: SIM118  # sqlite3.Row iterates values
			"exceptions.json": repository.list_exceptions(connection, run_id),
			"log.json": repository.list_log(connection, run_id),
			"submissions.json": repository.list_batches(connection, run_id),
		}
		text = render_report(connection, run_id)
	to.mkdir(parents=True, exist_ok=True)
	for name, content in files.items():
		(to / name).write_text(json.dumps(content, indent=2, default=str) + "\n", encoding="utf-8", newline="\n")
	(to / "report.md").write_text(text or "", encoding="utf-8", newline="\n")
	console.print(f"Run {run_id} exported to {to}: {', '.join([*files, 'report.md'])}")


@app.command()
def serve(
	host: Annotated[str | None, typer.Option(help="Address to listen on (default: API_HOST or 127.0.0.1).")] = None,
	port: Annotated[int | None, typer.Option(help="Port to listen on (default: API_PORT or 8000).")] = None,
) -> None:
	"""Start the HTTP API. Interactive docs: http://127.0.0.1:8000/docs."""
	settings = load_settings()
	uvicorn.run(create_app(settings), host=host or settings.api_host, port=port or settings.api_port)
