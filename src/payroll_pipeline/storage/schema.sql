-- The database for the payroll pipeline (D-0001, D-0003).
-- Money is stored as TEXT holding an exact decimal ("15503.60"): SQLite has no decimal type, and REAL is a float.
-- Every statement is idempotent, so the schema is applied on every connection.

-- One row per pipeline run: the counts the API reports.
CREATE TABLE IF NOT EXISTS runs (
	id               INTEGER PRIMARY KEY AUTOINCREMENT,
	file_name        TEXT    NOT NULL,
	file_sha256      TEXT    NOT NULL,
	started_at       TEXT    NOT NULL,
	rows_read        INTEGER NOT NULL DEFAULT 0,
	loaded           INTEGER NOT NULL DEFAULT 0,  -- inserted + unchanged
	inserted         INTEGER NOT NULL DEFAULT 0,  -- new (PIN, period) records
	unchanged        INTEGER NOT NULL DEFAULT 0,  -- already stored with the same gross: a safe re-run
	rejected         INTEGER NOT NULL DEFAULT 0,
	duplicates       INTEGER NOT NULL DEFAULT 0,
	conflicts        INTEGER NOT NULL DEFAULT 0,  -- conflicting rows (Q-0001)
	conflict_groups  INTEGER NOT NULL DEFAULT 0,  -- distinct (PIN, period) groups in conflict
	fixes            INTEGER NOT NULL DEFAULT 0   -- cleaning changes made
);

-- One clean, taxed record per employee and month. The UNIQUE key is what makes a re-run safe.
CREATE TABLE IF NOT EXISTS payroll_records (
	id                 INTEGER PRIMARY KEY AUTOINCREMENT,
	kra_pin            TEXT    NOT NULL,
	period             TEXT    NOT NULL,
	employee_id        TEXT    NOT NULL,
	full_name          TEXT    NOT NULL,
	department         TEXT    NOT NULL,
	payment_date       TEXT    NOT NULL,
	gross_salary       TEXT    NOT NULL,
	nssf               TEXT    NOT NULL,
	shif               TEXT    NOT NULL,
	housing_levy       TEXT    NOT NULL,
	taxable_pay        TEXT    NOT NULL,
	tax_before_relief  TEXT    NOT NULL,
	paye               TEXT    NOT NULL,
	first_run_id       INTEGER NOT NULL REFERENCES runs (id),
	last_run_id        INTEGER NOT NULL REFERENCES runs (id),
	source_line        INTEGER NOT NULL,
	UNIQUE (kra_pin, period)
);

-- Every rejected or conflicting row of a run, with its line and reasons: GET /runs/{id}/exceptions.
CREATE TABLE IF NOT EXISTS run_exceptions (
	id           INTEGER PRIMARY KEY AUTOINCREMENT,
	run_id       INTEGER NOT NULL REFERENCES runs (id),
	kind         TEXT    NOT NULL CHECK (kind IN ('rejected', 'conflict')),
	line_number  INTEGER NOT NULL,
	kra_pin      TEXT    NOT NULL,
	period       TEXT    NOT NULL,
	reasons      TEXT    NOT NULL,  -- JSON list of sentences
	row_data     TEXT    NOT NULL   -- JSON object: the row as cleaned, for the reviewer
);

-- What a run changed or dropped without rejecting: cleaning fixes and duplicate repeats.
CREATE TABLE IF NOT EXISTS run_log (
	id           INTEGER PRIMARY KEY AUTOINCREMENT,
	run_id       INTEGER NOT NULL REFERENCES runs (id),
	kind         TEXT    NOT NULL CHECK (kind IN ('fix', 'duplicate')),
	line_number  INTEGER NOT NULL,
	detail       TEXT    NOT NULL   -- JSON object
);

CREATE INDEX IF NOT EXISTS run_exceptions_by_run ON run_exceptions (run_id, line_number);
CREATE INDEX IF NOT EXISTS run_log_by_run ON run_log (run_id, line_number);
