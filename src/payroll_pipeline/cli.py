"""Command-line interface: `uv run payroll --help`.

The CLI only parses arguments, calls the pipeline or the submitter, and prints the result (D-0001).
Commands are added as each part of the project lands.
"""

from typing import Annotated

import typer
import uvicorn

from payroll_pipeline import __version__
from payroll_pipeline.api.main import create_app
from payroll_pipeline.settings import load_settings

app = typer.Typer(help="Clean a payroll file, calculate PAYE and file it with the tax gateway.", no_args_is_help=True)


@app.callback()
def main() -> None:
	"""Group the commands, so each is called by name (`payroll version`)."""


@app.command()
def version() -> None:
	"""Print the installed version."""
	typer.echo(__version__)


@app.command()
def serve(
	host: Annotated[str | None, typer.Option(help="Address to listen on (default: API_HOST or 127.0.0.1).")] = None,
	port: Annotated[int | None, typer.Option(help="Port to listen on (default: API_PORT or 8000).")] = None,
) -> None:
	"""Start the HTTP API. Interactive docs: http://127.0.0.1:8000/docs."""
	settings = load_settings()
	uvicorn.run(create_app(settings), host=host or settings.api_host, port=port or settings.api_port)
