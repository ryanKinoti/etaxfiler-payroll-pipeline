"""One batch, filed safely: retry only what is safe, always with the same key, within a limit (D-0004).

A fake gateway (httpx MockTransport) answers from a script, and `sleep` is recorded instead of slept.
"""

import json

import httpx
import pytest

from payroll_pipeline.gateway.client import GatewayClient, GatewayError, retry_after_seconds

RECORDS = [{"kra_pin": "A123456789B", "period": "2026-08", "paye": "15503.60"}]
OK = {"accepted": 1, "rejected": [], "receipt": "RCPT-00001"}

Answer = httpx.Response | Exception


class ScriptedGateway:
	"""Answers each request with the next scripted response (or raises the next scripted error)."""

	def __init__(self, *answers: Answer) -> None:
		self.answers = list(answers)
		self.requests: list[httpx.Request] = []

	def __call__(self, request: httpx.Request) -> httpx.Response:
		self.requests.append(request)
		answer = self.answers.pop(0)
		if isinstance(answer, Exception):
			raise answer
		return answer

	@property
	def keys(self) -> list[str | None]:
		return [request.headers.get("Idempotency-Key") for request in self.requests]


def _client(gateway: ScriptedGateway, sleeps: list[float], max_attempts: int = 5) -> GatewayClient:
	return GatewayClient(
		"http://gateway.test/",
		max_attempts=max_attempts,
		http=httpx.Client(transport=httpx.MockTransport(gateway)),
		sleep=sleeps.append,
	)


def ok(headers: dict[str, str] | None = None) -> httpx.Response:
	return httpx.Response(200, json=OK, headers=headers)


def status(code: int, headers: dict[str, str] | None = None) -> httpx.Response:
	return httpx.Response(code, json={"error": "nope"}, headers=headers)


# ── Success ──────────────────────────────────────────────────────────────────


def test_a_first_time_success_sends_the_key_and_the_records_once() -> None:
	gateway = ScriptedGateway(ok())
	sleeps: list[float] = []

	reply = _client(gateway, sleeps).post_batch(RECORDS, "key-1")

	assert (reply.body, reply.attempts, reply.replayed) == (OK, 1, False)
	(request,) = gateway.requests
	assert str(request.url) == "http://gateway.test/v1/returns/batch"
	assert request.headers["Idempotency-Key"] == "key-1"
	assert json.loads(request.content) == {"records": RECORDS}
	assert sleeps == []


def test_a_replayed_answer_is_reported_as_a_replay() -> None:
	reply = _client(ScriptedGateway(ok({"X-Idempotent-Replay": "true"})), []).post_batch(RECORDS, "key-1")

	assert reply.replayed is True


# ── Safe retries: same key, a wait, then success ─────────────────────────────


def test_a_503_is_retried_with_the_same_key_after_a_backoff() -> None:
	gateway = ScriptedGateway(status(503), ok())
	sleeps: list[float] = []

	reply = _client(gateway, sleeps).post_batch(RECORDS, "key-1")

	assert reply.attempts == 2
	assert gateway.keys == ["key-1", "key-1"]
	assert sleeps == [0.5]


def test_a_429_waits_as_long_as_retry_after_says() -> None:
	gateway = ScriptedGateway(status(429, {"Retry-After": "1"}), ok())
	sleeps: list[float] = []

	assert _client(gateway, sleeps).post_batch(RECORDS, "key-1").attempts == 2
	assert gateway.keys == ["key-1", "key-1"]
	assert sleeps == [1.0]


def test_a_retry_after_of_zero_is_obeyed_not_replaced_by_the_backoff() -> None:
	sleeps: list[float] = []

	_client(ScriptedGateway(status(429, {"Retry-After": "0"}), ok()), sleeps).post_batch(RECORDS, "key-1")

	assert sleeps == [0.0]


@pytest.mark.parametrize(
	"error",
	[httpx.ConnectError("refused"), httpx.ReadTimeout("slow"), httpx.RemoteProtocolError("dropped")],
)
def test_a_timeout_or_dropped_connection_is_retried_with_the_same_key(error: Exception) -> None:
	gateway = ScriptedGateway(error, ok())
	sleeps: list[float] = []

	assert _client(gateway, sleeps).post_batch(RECORDS, "key-1").attempts == 2
	assert gateway.keys == ["key-1", "key-1"]


# ── Limits and final refusals ────────────────────────────────────────────────


def test_it_gives_up_after_max_attempts_with_doubling_waits_between_them() -> None:
	gateway = ScriptedGateway(*[status(503)] * 5)
	sleeps: list[float] = []

	with pytest.raises(GatewayError, match="gave up after 5 attempts; last: gateway answered 503") as raised:
		_client(gateway, sleeps).post_batch(RECORDS, "key-1")

	assert (raised.value.attempts, raised.value.status) == (5, 503)
	assert len(gateway.requests) == 5
	assert set(gateway.keys) == {"key-1"}
	assert sleeps == [0.5, 1.0, 2.0, 4.0]  # no wait after the last attempt


def test_the_backoff_is_capped() -> None:
	sleeps: list[float] = []

	with pytest.raises(GatewayError):
		_client(ScriptedGateway(*[status(503)] * 7), sleeps, max_attempts=7).post_batch(RECORDS, "key-1")

	assert sleeps == [0.5, 1.0, 2.0, 4.0, 8.0, 8.0]


def test_a_gateway_that_never_answers_fails_without_a_status() -> None:
	with pytest.raises(GatewayError, match="ConnectError") as raised:
		_client(ScriptedGateway(*[httpx.ConnectError("refused")] * 5), []).post_batch(RECORDS, "key-1")

	assert raised.value.status is None


@pytest.mark.parametrize("code", [400, 404, 422, 500])
def test_a_status_that_retrying_cannot_fix_stops_at_once(code: int) -> None:
	gateway = ScriptedGateway(status(code))
	sleeps: list[float] = []

	with pytest.raises(GatewayError, match=f"refused the batch with {code}") as raised:
		_client(gateway, sleeps).post_batch(RECORDS, "key-1")

	assert (raised.value.attempts, raised.value.status) == (1, code)
	assert len(gateway.requests) == 1
	assert sleeps == []


@pytest.mark.parametrize(
	("response", "message"),
	[(httpx.Response(200, text="not json"), "without JSON"), (httpx.Response(200, json=[1]), "without a JSON object")],
)
def test_a_200_that_is_not_a_json_object_is_an_error(response: httpx.Response, message: str) -> None:
	with pytest.raises(GatewayError, match=message):
		_client(ScriptedGateway(response), []).post_batch(RECORDS, "key-1")


# ── Retry-After parsing ──────────────────────────────────────────────────────


@pytest.mark.parametrize(
	("header", "expected"),
	[
		(None, None),
		("1", 1.0),
		(" 2.5 ", 2.5),
		("0", 0.0),
		("999", 30.0),  # capped
		("-1", None),
		("nan", None),
		("Wed, 21 Oct 2026 07:28:00 GMT", None),  # the date form is not used by this gateway
	],
)
def test_retry_after_seconds(header: str | None, expected: float | None) -> None:
	assert retry_after_seconds(header) == expected


def test_the_default_http_client_can_be_closed() -> None:
	client = GatewayClient("http://gateway.test")

	client.close()

	assert client.http.is_closed
