"""A short Markdown data-quality report for one run: what was read, fixed, dropped, rejected, held and filed.

Built only from what the run stored, so it can be produced at any time, from the CLI or the API.
"""

import sqlite3
from typing import Any

from payroll_pipeline.storage import repository


def _cell(value: object) -> str:
	"""Make a value safe inside a Markdown table cell."""
	return str(value).replace("|", "\\|").replace("\n", " ")


def _table(headers: list[str], rows: list[list[object]]) -> list[str]:
	"""A Markdown table, or a line saying there is nothing to show."""
	if not rows:
		return ["None.", ""]
	lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
	lines += ["| " + " | ".join(_cell(value) for value in row) + " |" for row in rows]
	return [*lines, ""]


def _counts(run: sqlite3.Row) -> list[str]:
	read, loaded, rejected = run["rows_read"], run["loaded"], run["rejected"]
	duplicates, conflicts = run["duplicates"], run["conflicts"]
	balanced = read == loaded + rejected + duplicates + conflicts
	return [
		"## Counts",
		"",
		*_table(
			["Rows read", "Loaded", "Rejected", "Duplicates dropped", "Conflicts (rows / groups)", "Fixes"],
			[[read, loaded, rejected, duplicates, f"{conflicts} / {run['conflict_groups']}", run["fixes"]]],
		),
		f"Loaded = {run['inserted']} new + {run['unchanged']} already stored unchanged.",
		"",
		f"Check: {read} read = {loaded} + {rejected} + {duplicates} + {conflicts} -> "
		f"{'every row is accounted for' if balanced else 'DOES NOT BALANCE'}.",
		"",
	]


def _submissions(batches: list[dict[str, Any]]) -> list[str]:
	if not batches:
		return ["## Filing with the gateway", "", "Not submitted yet.", ""]
	rows = [
		[
			batch["id"],
			batch["idempotency_key"][:12] + "...",
			batch["status"],
			batch["attempts"],
			batch["receipt"] or "-",
			batch["accepted"],
			batch["rejected"],
			"yes" if batch["replayed"] else "no",
		]
		for batch in batches
	]
	problems = [
		[problem["kra_pin"], problem["period"], problem["outcome"], problem["reason"]]
		for batch in batches
		for problem in batch["problems"]
	]
	return [
		"## Filing with the gateway",
		"",
		*_table(["Batch", "Key", "Status", "Attempts", "Receipt", "Accepted", "Rejected", "Replayed"], rows),
		"Records the gateway rejected or that could not be sent:",
		"",
		*_table(["KRA PIN", "Period", "Outcome", "Reason"], problems),
	]


def render_report(connection: sqlite3.Connection, run_id: int) -> str | None:
	"""Build the Markdown report for a run, or None if there is no such run."""
	run = repository.get_run(connection, run_id)
	if run is None:
		return None
	log = repository.list_log(connection, run_id)
	exceptions = repository.list_exceptions(connection, run_id)
	fixes = [[e["line_number"], e["field"], e["before"], e["after"], e["rule"]] for e in log if e["kind"] == "fix"]
	duplicates = [
		[e["line_number"], e["first_line"], ", ".join(e["differences"]) or "none"]
		for e in log
		if e["kind"] == "duplicate"
	]
	rejected = [[e["line_number"], "; ".join(e["reasons"])] for e in exceptions if e["kind"] == "rejected"]
	conflicts = [
		[e["line_number"], e["kra_pin"], e["period"], e["row"].get("gross_salary", ""), "; ".join(e["reasons"])]
		for e in exceptions
		if e["kind"] == "conflict"
	]
	lines = [
		f"# Data-quality report - run {run_id}",
		"",
		f"- File: `{run['file_name']}` (sha256 `{run['file_sha256'][:16]}...`)",
		f"- Started: {run['started_at']}",
		"- Line numbers are file lines; the header is line 1.",
		"",
		*_counts(run),
		"## Fixed by cleaning",
		"",
		*_table(["Line", "Field", "Before", "After", "Rule"], fixes),
		"## Duplicates dropped",
		"",
		*_table(["Line", "Repeat of line", "Other fields that differ"], duplicates),
		"## Rejected rows",
		"",
		*_table(["Line", "Reasons"], rejected),
		"## Conflicts held for review",
		"",
		*_table(["Line", "KRA PIN", "Period", "Gross", "Reason"], conflicts),
		*_submissions(repository.list_batches(connection, run_id)),
	]
	return "\n".join(lines).rstrip("\n") + "\n"
