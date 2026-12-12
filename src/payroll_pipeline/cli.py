"""Command-line interface: `uv run payroll --help`.

The CLI only parses arguments, calls the pipeline or the submitter, and prints the result (D-0001).
Commands are added as each part of the project lands.
"""

import typer

from payroll_pipeline import __version__

app = typer.Typer(help="Clean a payroll file, calculate PAYE and file it with the tax gateway.", no_args_is_help=True)


@app.callback()
def main() -> None:
	"""Group the commands, so each is called by name (`payroll version`)."""


@app.command()
def version() -> None:
	"""Print the installed version."""
	typer.echo(__version__)
