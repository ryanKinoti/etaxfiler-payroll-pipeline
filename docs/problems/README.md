# Problems — Etaxfiler payroll pipeline

Every problem record for this project, newest first — open and resolved alike. Resolved ones stay: they are the
project's library of lessons. The PID (Section 8) lists only the open ones. Agents read this index at every session
start: "Watch for" is the symptom that means a problem is back.

Each ID links to its record.

| ID | Title | Severity | Status | First noticed | Resolved | Watch for (the symptom) | Lesson (one line) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [P-0002](0002-access-log-printed-kra-pins.md) | The web server's access log printed full KRA PINs from request paths | 🟡 significant | resolved | 2026-12-12 | 2026-12-12 | a full PIN in uvicorn's `GET /employees/...` log lines | Check the server's and framework's logs for personal data, not only your own; run the real server once |
| [P-0001](0001-pycharm-runner-crashes-on-cov-arguments.md) | PyCharm's test runner exits 1 when the run configuration passes --cov | 🟢 minor | resolved | 2026-12-12 | 2026-12-12 | `KeyError: 'name'` in teamcity/pytest_plugin.py; IDE exit 1 with every test passed | Keep --cov out of IDE run configs; reload .run/ files in the IDE after editing them outside it |
