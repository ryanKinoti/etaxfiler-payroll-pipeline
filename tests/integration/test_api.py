"""The HTTP API through FastAPI's test client, on a real SQLite file. Expected numbers come from the hand analysis."""

import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from payroll_pipeline.api.deps import get_gateway
from payroll_pipeline.api.log_privacy import PinMaskingFilter
from payroll_pipeline.api.main import create_app
from payroll_pipeline.api.routers import runs
from payroll_pipeline.rules import RulesError
from payroll_pipeline.settings import load_settings
from tests.fakes import FakeGateway, fake_client

REPO = Path(__file__).resolve().parents[2]
SAMPLE = REPO / "data" / "payroll_sample.csv"


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
	settings = load_settings(
		{"PAYROLL_DB_PATH": str(tmp_path / "payroll.db"), "TAX_RULES_PATH": str(REPO / "config" / "tax_rules.toml")}
	)
	with TestClient(create_app(settings)) as test_client:
		yield test_client


def _upload(client: TestClient, content: bytes | None = None, name: str = "payroll_sample.csv") -> Any:
	data = SAMPLE.read_bytes() if content is None else content
	return client.post("/runs", files={"file": (name, data, "text/csv")})


def _error(response: Any, status: int, code: str) -> str:
	body = response.json()
	assert response.status_code == status
	assert body["status"] == status
	assert body["code"] == code
	assert isinstance(body["message"], str) and body["message"]
	message: str = body["message"]
	return message


# ── Runs ─────────────────────────────────────────────────────────────────────


def test_uploading_the_sample_returns_the_expected_counts(client: TestClient) -> None:
	response = _upload(client)

	assert response.status_code == 201
	run = response.json()
	assert run["file_name"] == "payroll_sample.csv"
	assert {key: run[key] for key in ("rows_read", "loaded", "rejected", "duplicates_dropped", "conflicts")} == {
		"rows_read": 64,
		"loaded": 47,
		"rejected": 11,
		"duplicates_dropped": 2,
		"conflicts": 4,
	}
	assert (run["conflict_groups"], run["inserted"], run["unchanged"], run["fixes"]) == (2, 47, 0, 5)


def test_get_run_returns_the_same_counts_and_a_second_upload_inserts_nothing(client: TestClient) -> None:
	first = _upload(client).json()
	second = _upload(client).json()

	assert client.get(f"/runs/{first['id']}").json() == first
	assert (second["loaded"], second["inserted"], second["unchanged"]) == (47, 0, 47)
	assert [run["id"] for run in client.get("/runs").json()] == [second["id"], first["id"]]


def test_exceptions_list_every_rejected_and_conflicting_row_with_its_line(client: TestClient) -> None:
	run_id = _upload(client).json()["id"]

	body = client.get(f"/runs/{run_id}/exceptions").json()

	assert body["run_id"] == run_id
	assert body["total"] == 15
	assert [e["line_number"] for e in body["exceptions"]] == [4, 7, 10, 24, 27, 32, 37, 40, 42, 46, 49, 52, 54, 64, 65]
	line_7 = next(e for e in body["exceptions"] if e["line_number"] == 7)
	assert line_7["kind"] == "rejected"
	assert line_7["reasons"] == ["gross salary -45000 must be above zero"]
	assert line_7["row"]["employee_id"] == "E101"


def test_the_log_lists_the_fixes_and_the_dropped_duplicates(client: TestClient) -> None:
	run_id = _upload(client).json()["id"]

	entries = client.get(f"/runs/{run_id}/log").json()["entries"]

	assert [(e["kind"], e["line_number"]) for e in entries] == [
		("fix", 5), ("fix", 6), ("fix", 9), ("fix", 12), ("fix", 18), ("duplicate", 62), ("duplicate", 63),
	]  # fmt: skip
	assert entries[1]["detail"]["before"] == "KES 62,000"
	assert entries[5]["detail"]["first_line"] == 22


@pytest.mark.parametrize("path", ["/runs/99", "/runs/99/exceptions", "/runs/99/log"])
def test_an_unknown_run_is_a_404_in_the_shared_shape(client: TestClient, path: str) -> None:
	assert _error(client.get(path), 404, "run_not_found") == "No run with id 99."


# ── Employees ────────────────────────────────────────────────────────────────


def test_employee_summary_gives_paye_by_month_as_exact_strings(client: TestClient) -> None:
	_upload(client)

	body = client.get("/employees/P126478448V/summary").json()

	# 85,000 a month: the brief's third example. September is held as a conflict, so it is absent.
	assert body["kra_pin"] == "P126478448V"
	assert [month["period"] for month in body["months"]] == ["2026-08", "2026-10"]
	assert body["months"][0] == {
		"period": "2026-08",
		"gross_salary": "85000.00",
		"nssf": "4320.00",
		"shif": "2337.50",
		"housing_levy": "1275.00",
		"taxable_pay": "77067.50",
		"tax_before_relief": "17903.60",
		"paye": "15503.60",
	}
	assert body["total_paye"] == "31007.20"


def test_the_pin_in_the_url_is_cleaned_like_a_file_row(client: TestClient) -> None:
	_upload(client)

	assert client.get("/employees/%20p126478448v%20/summary").json()["kra_pin"] == "P126478448V"


def test_an_invalid_pin_is_a_422_and_an_unknown_one_a_404(client: TestClient) -> None:
	_upload(client)

	assert "is not valid" in _error(client.get("/employees/A12345678/summary"), 422, "invalid_pin")
	assert _error(client.get("/employees/A000000000Z/summary"), 404, "employee_not_found") == (
		"No stored records for KRA PIN A000000000Z."
	)


# ── Bad requests, in the shared error shape ──────────────────────────────────


def test_a_file_with_the_wrong_header_is_refused_and_no_run_is_stored(client: TestClient) -> None:
	message = _error(_upload(client, b"name,salary\nAnn,100\n", "wrong.csv"), 422, "invalid_file")

	assert "header" in message
	assert client.get("/runs").json() == []


def test_a_file_that_is_not_utf8_is_refused(client: TestClient) -> None:
	assert "not UTF-8" in _error(_upload(client, b"\xff\xfe\x00bad"), 422, "invalid_file")


def test_a_file_over_the_size_limit_is_refused(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(runs, "MAX_UPLOAD_BYTES", 100)

	_error(_upload(client), 413, "file_too_large")
	assert client.get("/runs").json() == []


def test_a_request_without_a_file_is_a_422(client: TestClient) -> None:
	assert "file" in _error(client.post("/runs"), 422, "invalid_request")


def test_a_run_id_that_is_not_a_number_is_a_422(client: TestClient) -> None:
	assert "run_id" in _error(client.get("/runs/abc"), 422, "invalid_request")


def test_an_unknown_path_and_a_wrong_method_use_the_shared_shape(client: TestClient) -> None:
	_error(client.get("/nowhere"), 404, "not_found")
	_error(client.delete("/runs"), 405, "method_not_allowed")


# ── Start-up ─────────────────────────────────────────────────────────────────


def test_health_reports_ok(client: TestClient) -> None:
	assert client.get("/health").json()["status"] == "ok"


def test_a_broken_rules_file_stops_start_up(tmp_path: Path) -> None:
	broken = tmp_path / "rules.toml"
	broken.write_text("tax_year = 2026\n", encoding="utf-8")

	with pytest.raises(RulesError):
		create_app(load_settings({"TAX_RULES_PATH": str(broken), "PAYROLL_DB_PATH": str(tmp_path / "x.db")}))


def test_starting_the_app_masks_pins_in_the_access_log(tmp_path: Path) -> None:
	access = logging.getLogger("uvicorn.access")
	for existing in [f for f in access.filters if isinstance(f, PinMaskingFilter)]:
		access.removeFilter(existing)

	create_app(
		load_settings(
			{"PAYROLL_DB_PATH": str(tmp_path / "x.db"), "TAX_RULES_PATH": str(REPO / "config" / "tax_rules.toml")}
		)
	)

	assert any(isinstance(existing, PinMaskingFilter) for existing in access.filters)


# ── Filing with the gateway ──────────────────────────────────────────────────


def _use_gateway(client: TestClient, gateway: FakeGateway) -> None:
	client.app.dependency_overrides[get_gateway] = lambda: fake_client(gateway)  # type: ignore[attr-defined]


def test_submit_files_the_run_and_the_batches_show_their_receipts(client: TestClient, gateway: FakeGateway) -> None:
	_use_gateway(client, gateway)
	run_id = _upload(client).json()["id"]

	submitted = client.post(f"/runs/{run_id}/submit").json()

	assert submitted == {
		"run_id": run_id,
		"batches": 5,
		"accepted": 47,
		"rejected": 0,
		"failed": 0,
		"receipts": ["RCPT-00001", "RCPT-00002", "RCPT-00003", "RCPT-00004", "RCPT-00005"],
	}
	batches = client.get(f"/runs/{run_id}/submissions").json()["batches"]
	assert [(b["status"], b["receipt"], b["accepted"]) for b in batches][-1] == ("processed", "RCPT-00005", 7)
	assert all(len(b["idempotency_key"]) == 64 and b["problems"] == [] for b in batches)
	assert client.post(f"/runs/{run_id}/submit").json()["batches"] == 0


def test_a_gateway_that_is_down_is_reported_not_raised(client: TestClient, gateway: FakeGateway) -> None:
	_use_gateway(client, gateway)
	gateway.down = True
	run_id = _upload(client).json()["id"]

	response = client.post(f"/runs/{run_id}/submit")

	assert response.status_code == 200
	assert (response.json()["failed"], response.json()["accepted"]) == (47, 0)
	batches = client.get(f"/runs/{run_id}/submissions").json()["batches"]
	assert {b["status"] for b in batches} == {"failed"}
	assert batches[0]["problems"][0]["outcome"] == "failed"


@pytest.mark.parametrize(("method", "path"), [("post", "/runs/99/submit"), ("get", "/runs/99/submissions")])
def test_submitting_an_unknown_run_is_a_404(client: TestClient, method: str, path: str) -> None:
	_error(client.request(method, path), 404, "run_not_found")


def test_the_real_gateway_dependency_points_at_the_configured_url(client: TestClient) -> None:
	request = type("Request", (), {"app": client.app})()

	dependency = get_gateway(request)
	gateway_client = next(dependency)

	assert gateway_client.url == "http://127.0.0.1:8099/v1/returns/batch"
	with pytest.raises(StopIteration):
		next(dependency)
	assert gateway_client.http.is_closed


def test_the_report_endpoint_returns_markdown(client: TestClient) -> None:
	run_id = _upload(client).json()["id"]

	response = client.get(f"/runs/{run_id}/report")

	assert response.status_code == 200
	assert response.headers["content-type"].startswith("text/markdown")
	assert response.text.startswith(f"# Data-quality report - run {run_id}")
	_error(client.get("/runs/99/report"), 404, "run_not_found")
