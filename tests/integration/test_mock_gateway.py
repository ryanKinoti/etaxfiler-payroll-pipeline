"""End to end against the real provided mock gateway, run unchanged on a free port (D-0004).

The provided gateway fails the first attempt of every 3rd new key with 503 and of every 5th with 429, so one
submission of the sample (5 batches) must meet both and still file all 47 records, each batch exactly once.
"""

import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

from payroll_pipeline.gateway.client import GatewayClient
from payroll_pipeline.gateway.submitter import submit_run
from payroll_pipeline.pipeline import run_file
from payroll_pipeline.rules import TaxRules
from payroll_pipeline.storage import repository
from payroll_pipeline.storage.db import connect

REPO = Path(__file__).resolve().parents[2]
SAMPLE = REPO / "data" / "payroll_sample.csv"

pytestmark = pytest.mark.integration


def _free_port() -> int:
	with socket.socket() as probe:
		probe.bind(("127.0.0.1", 0))
		port: int = probe.getsockname()[1]
		return port


@pytest.fixture(scope="module")
def gateway_url() -> Iterator[str]:
	"""Start a fresh copy of the provided gateway (so its counters start at zero) and stop it afterwards."""
	port = _free_port()
	process = subprocess.Popen(
		[sys.executable, str(REPO / "tools" / "serve_mock_gateway.py"), "--port", str(port)],
		stdout=subprocess.DEVNULL,
		stderr=subprocess.DEVNULL,
	)
	url = f"http://127.0.0.1:{port}"
	try:
		for _ in range(50):
			try:
				httpx.get(f"{url}/v1/receipts/RCPT-00000", timeout=0.5)
				break
			except httpx.TransportError:
				time.sleep(0.1)
		else:
			pytest.fail("the mock gateway did not start")
		yield url
	finally:
		process.terminate()
		process.wait(timeout=5)


def test_the_sample_is_filed_once_through_503s_and_429s_and_replayed_after_lost_records(
	gateway_url: str, rules: TaxRules, tmp_path: Path
) -> None:
	first_db = connect(tmp_path / "first.db")
	run_id = run_file(first_db, SAMPLE, rules).run_id

	first = submit_run(first_db, run_id, GatewayClient(gateway_url), batch_size=10)

	assert (first.batches, first.accepted, first.rejected, first.failed) == (5, 47, 0, 0)
	batches = repository.list_batches(first_db, run_id)
	assert [b["attempts"] for b in batches] == [1, 1, 2, 1, 2]  # key 3 met a 503, key 5 a 429
	assert [b["replayed"] for b in batches] == [False] * 5
	assert submit_run(first_db, run_id, GatewayClient(gateway_url), batch_size=10).batches == 0
	receipts = httpx.get(f"{gateway_url}/v1/receipts/{first.receipts[2]}").json()
	assert receipts == {"accepted": 10, "rejected": [], "receipt": first.receipts[2]}
	first_db.close()

	# Our records are lost: a fresh database builds the same batches, so the same keys, and the gateway replays.
	second_db = connect(tmp_path / "second.db")
	second_run = run_file(second_db, SAMPLE, rules).run_id
	second = submit_run(second_db, second_run, GatewayClient(gateway_url), batch_size=10)

	assert second.receipts == first.receipts
	assert [b["replayed"] for b in repository.list_batches(second_db, second_run)] == [True] * 5
	second_db.close()
