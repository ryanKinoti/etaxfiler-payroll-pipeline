"""Open the SQLite database and make sure its tables exist."""

import sqlite3
from importlib.resources import files
from pathlib import Path

SCHEMA = files("payroll_pipeline.storage").joinpath("schema.sql").read_text(encoding="utf-8")


def connect(path: Path | str) -> sqlite3.Connection:
	"""Open (or create) the database and apply the schema.

	Args:
		path: The database file, or ":memory:" for a throwaway database (tests).

	Returns:
		A connection whose rows can be read by column name, with foreign keys enforced.
	"""
	if str(path) != ":memory:":
		Path(path).parent.mkdir(parents=True, exist_ok=True)
	# check_same_thread=False: FastAPI may serve a request on another thread; each request gets its own connection.
	connection = sqlite3.connect(path, check_same_thread=False)
	connection.row_factory = sqlite3.Row
	connection.execute("PRAGMA foreign_keys = ON")
	connection.executescript(SCHEMA)
	return connection
