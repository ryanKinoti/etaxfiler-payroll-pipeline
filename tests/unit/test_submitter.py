"""Batches, keys and stored outcomes: nothing filed twice, nothing lost (D-0004).

The pipeline runs on the real sample file into a temporary database; the gateway is a fake that keeps its own
idempotency store, like the real one.
"""

import json
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

from payroll_pipeline.gateway.client import GatewayClient
from payroll_pipeline.gateway.submitter import batches_of, idempotency_key, submit_run
from payroll_pipeline.pipeline import run_file
from payroll_pipeline.rules import TaxRules
from payroll_pipeline.storage import repository
from payroll_pipeline.storage.db import connect
from tests.fakes import FakeGateway, fake_client

SAMPLE = Path(__file__).resolve().parents[2] / "data" / "payroll_sample.csv"


@pytest.fixture
def db(tmp_path: Path) -> Iterator[sqlite3.Connection]:
	connection = connect(tmp_path / "payroll.db")
	yield connection
	connection.close()


def _client(gateway: FakeGateway) -> GatewayClient:
	return fake_client(gateway)


# ── Keys and batches ─────────────────────────────────────────────────────────


def test_the_same_records_always_give_the_same_key() -> None:
	records = [{"kra_pin": "A123456789B", "period": "2026-08", "paye": "15503.60"}]
	reordered = [{"paye": "15503.60", "period": "2026-08", "kra_pin": "A123456789B"}]

	assert idempotency_key(records) == idempotency_key(reordered)
	assert len(idempotency_key(records)) == 64


def test_different_records_give_different_keys() -> None:
	one = [{"kra_pin": "A123456789B", "period": "2026-08", "paye": "15503.60"}]
	other = [{"kra_pin": "A123456789B", "period": "2026-08", "paye": "15503.61"}]

	assert idempotency_key(one) != idempotency_key(other)


@pytest.mark.parametrize(("count", "sizes"), [(47, [10, 10, 10, 10, 7]), (20, [10, 10]), (3, [3]), (0, [])])
def test_batches_are_consecutive_and_never_empty(count: int, sizes: list[int]) -> None:
	rows = list(range(count))

	batches = batches_of(rows, 10)  # type: ignore[arg-type]

	assert [len(batch) for batch in batches] == sizes
	assert [row for batch in batches for row in batch] == rows


# ── Submitting a run ─────────────────────────────────────────────────────────


def test_a_run_is_filed_in_batches_and_every_receipt_is_stored(
	db: sqlite3.Connection, rules: TaxRules, gateway: FakeGateway
) -> None:
	run_id = run_file(db, SAMPLE, rules).run_id

	result = submit_run(db, run_id, _client(gateway), batch_size=10)

	assert (result.batches, result.accepted, result.rejected, result.failed) == (5, 47, 0, 0)
	assert result.receipts == ["RCPT-00001", "RCPT-00002", "RCPT-00003", "RCPT-00004", "RCPT-00005"]
	batches = repository.list_batches(db, run_id)
	assert [(b["status"], b["accepted"], b["attempts"]) for b in batches] == [("processed", 10, 1)] * 4 + [
		("processed", 7, 1)
	]
	assert [b["receipt"] for b in batches] == result.receipts
	assert [b["idempotency_key"] for b in batches] == [key for key, _ in gateway.calls]
	sent = [record for _, records in gateway.calls for record in records]
	assert len(sent) == 47
	assert sent == sorted(sent, key=lambda record: (record["kra_pin"], record["period"]))
	assert {"kra_pin": "P126478448V", "period": "2026-08", "paye": "15503.60"} in sent


def test_submitting_again_sends_nothing(db: sqlite3.Connection, rules: TaxRules, gateway: FakeGateway) -> None:
	run_id = run_file(db, SAMPLE, rules).run_id
	submit_run(db, run_id, _client(gateway), batch_size=10)

	again = submit_run(db, run_id, _client(gateway), batch_size=10)

	assert (again.batches, again.accepted) == (0, 0)
	assert len(gateway.calls) == 5


def test_a_rerun_of_the_same_file_has_nothing_new_to_file(
	db: sqlite3.Connection, rules: TaxRules, gateway: FakeGateway
) -> None:
	first = run_file(db, SAMPLE, rules).run_id
	submit_run(db, first, _client(gateway), batch_size=10)
	second = run_file(db, SAMPLE, rules).run_id

	assert submit_run(db, second, _client(gateway), batch_size=10).batches == 0


def test_losing_our_records_still_files_nothing_twice(tmp_path: Path, rules: TaxRules, gateway: FakeGateway) -> None:
	# Two separate databases stand in for "our submission records were lost": the keys repeat, the gateway replays.
	for name in ("first.db", "second.db"):
		db = connect(tmp_path / name)
		run_id = run_file(db, SAMPLE, rules).run_id
		result = submit_run(db, run_id, _client(gateway), batch_size=10)
		replayed = [batch["replayed"] for batch in repository.list_batches(db, run_id)]
		db.close()

	assert result.receipts == ["RCPT-00001", "RCPT-00002", "RCPT-00003", "RCPT-00004", "RCPT-00005"]
	assert replayed == [True] * 5
	assert len(gateway.store) == 5  # five batches filed, ever


def test_records_the_gateway_rejects_are_stored_with_the_reason_and_not_resent(
	db: sqlite3.Connection, rules: TaxRules, gateway: FakeGateway
) -> None:
	gateway.reject_pin = "P126478448V"  # two months of Joseph Mwangi's records
	run_id = run_file(db, SAMPLE, rules).run_id

	result = submit_run(db, run_id, _client(gateway), batch_size=10)

	assert (result.accepted, result.rejected) == (45, 2)
	problems = [problem for batch in repository.list_batches(db, run_id) for problem in batch["problems"]]
	assert problems == [
		{"kra_pin": "P126478448V", "period": "2026-08", "outcome": "rejected", "reason": "invalid kra_pin"},
		{"kra_pin": "P126478448V", "period": "2026-10", "outcome": "rejected", "reason": "invalid kra_pin"},
	]
	assert submit_run(db, run_id, _client(gateway), batch_size=10).batches == 0


def test_when_the_gateway_is_down_batches_fail_and_are_filed_later_with_the_same_keys(
	db: sqlite3.Connection, rules: TaxRules, gateway: FakeGateway
) -> None:
	run_id = run_file(db, SAMPLE, rules).run_id
	gateway.down = True

	down = submit_run(db, run_id, _client(gateway), batch_size=10)

	assert (down.batches, down.accepted, down.failed) == (5, 0, 47)
	failed = repository.list_batches(db, run_id)
	assert {b["status"] for b in failed} == {"failed"}
	assert failed[0]["attempts"] == 5
	assert failed[0]["http_status"] == 503
	assert "gave up after 5 attempts" in failed[0]["error"]
	assert len(failed[0]["problems"]) == 10

	gateway.down = False
	up = submit_run(db, run_id, _client(gateway), batch_size=10)

	assert (up.batches, up.accepted, up.failed) == (5, 47, 0)
	later = repository.list_batches(db, run_id)[5:]
	assert [b["idempotency_key"] for b in later] == [b["idempotency_key"] for b in failed]


def test_a_rejection_index_outside_the_batch_is_ignored(db: sqlite3.Connection, rules: TaxRules) -> None:
	def odd_gateway(request: httpx.Request) -> httpx.Response:
		size = len(json.loads(request.content)["records"])
		body = {"accepted": size, "rejected": [{"index": 99, "reason": "?"}, "junk"], "receipt": "RCPT-1"}
		return httpx.Response(200, json=body)

	run_id = run_file(db, SAMPLE, rules).run_id
	client = GatewayClient("http://gateway.test", http=httpx.Client(transport=httpx.MockTransport(odd_gateway)))

	result = submit_run(db, run_id, client, batch_size=50)

	assert (result.accepted, result.rejected) == (47, 0)


def test_a_reply_without_a_receipt_or_a_rejection_list_still_counts_as_accepted(
	db: sqlite3.Connection, rules: TaxRules
) -> None:
	def bare_gateway(_: httpx.Request) -> httpx.Response:
		return httpx.Response(200, json={"accepted": 47, "rejected": "none"})

	run_id = run_file(db, SAMPLE, rules).run_id
	client = GatewayClient("http://gateway.test", http=httpx.Client(transport=httpx.MockTransport(bare_gateway)))

	result = submit_run(db, run_id, client, batch_size=50)

	assert (result.accepted, result.rejected, result.receipts) == (47, 0, [])
	assert repository.list_batches(db, run_id)[0]["receipt"] is None


# ── Prover findings: no double filing after an ambiguous failure, and re-runs keep their records ──


EXTRA_EMPLOYEE = "E200,Abel Achieng,A000000001A,2026-08,50000,IT,2026-08-28\r\n"  # sorts before every sample PIN


def test_a_batch_lost_after_filing_is_resent_whole_even_when_a_new_record_sorts_first(
	tmp_path: Path, db: sqlite3.Connection, rules: TaxRules, gateway: FakeGateway
) -> None:
	# Prover PA-16: run A's batches reach the gateway but every answer is lost, so they are stored as failed.
	run_a = run_file(db, SAMPLE, rules).run_id
	gateway.ambiguous = True
	assert submit_run(db, run_a, _client(gateway), batch_size=10).failed == 47
	gateway.ambiguous = False

	# Run B is the same file plus one employee who sorts first: regrouping would change every key and file again.
	bigger = tmp_path / "bigger.csv"
	bigger.write_bytes(SAMPLE.read_bytes() + EXTRA_EMPLOYEE.encode())
	run_b = run_file(db, bigger, rules).run_id
	result = submit_run(db, run_b, _client(gateway), batch_size=10)

	assert (result.accepted, result.failed) == (48, 0)
	assert len(gateway.filed) == 48  # 47 filed once by run A's lost batches, 1 new: nothing filed twice
	assert len(set(gateway.filed)) == 48
	replayed = [batch["replayed"] for batch in repository.list_batches(db, run_b)]
	assert replayed == [True] * 5 + [False]
	assert submit_run(db, run_a, _client(gateway), batch_size=10).batches == 0


def test_changing_the_batch_size_after_a_lost_answer_files_nothing_twice(
	db: sqlite3.Connection, rules: TaxRules, gateway: FakeGateway
) -> None:
	# Prover PA-17: a failed batch is resent at its own size, whatever the batch size is now.
	run_id = run_file(db, SAMPLE, rules).run_id
	gateway.ambiguous = True
	submit_run(db, run_id, _client(gateway), batch_size=10)
	gateway.ambiguous = False

	result = submit_run(db, run_id, _client(gateway), batch_size=7)

	assert (result.batches, result.accepted) == (5, 47)
	assert len(gateway.filed) == len(set(gateway.filed)) == 47


def test_a_rerun_files_records_the_first_run_never_submitted(
	db: sqlite3.Connection, rules: TaxRules, gateway: FakeGateway
) -> None:
	# Prover B14: the second run's unchanged records still belong to it.
	run_file(db, SAMPLE, rules)
	second = run_file(db, SAMPLE, rules).run_id

	assert submit_run(db, second, _client(gateway), batch_size=10).accepted == 47


def test_another_runs_failed_batch_that_shares_no_records_is_left_alone(
	tmp_path: Path, db: sqlite3.Connection, rules: TaxRules, gateway: FakeGateway
) -> None:
	run_a = run_file(db, SAMPLE, rules).run_id
	gateway.down = True
	submit_run(db, run_a, _client(gateway), batch_size=10)
	gateway.down = False
	header = SAMPLE.read_bytes().split(b"\r\n", 1)[0]
	other = tmp_path / "other.csv"
	other.write_bytes(header + b"\r\n" + EXTRA_EMPLOYEE.encode())
	run_b = run_file(db, other, rules).run_id

	result = submit_run(db, run_b, _client(gateway), batch_size=10)

	assert (result.batches, result.accepted) == (1, 1)
	assert submit_run(db, run_a, _client(gateway), batch_size=10).accepted == 47
