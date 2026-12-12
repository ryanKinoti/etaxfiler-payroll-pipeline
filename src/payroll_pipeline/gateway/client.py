"""Send one batch to the gateway, retrying only when it is safe to (D-0004).

A retry is safe because every attempt carries the **same Idempotency-Key**: if an earlier attempt did reach the
gateway, the gateway answers from its store instead of filing again. What is retried, and what is not:

	503, 429, timeouts, dropped connections  → wait, then try again with the same key (at most `max_attempts`)
	200                                       → done: the gateway's answer is returned
	anything else (400, 404, 422, 500, …)    → stop: retrying cannot help, the batch is reported as failed

The wait honours the gateway's Retry-After header when it sends one, otherwise doubles from `backoff_base`
(0.5 s, 1 s, 2 s, …) up to `backoff_cap`.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

RETRYABLE_STATUSES = frozenset({429, 503})
MAX_RETRY_AFTER_SECONDS = 30.0  # never let a gateway park us for longer than this on one wait


class GatewayError(Exception):
	"""The batch could not be confirmed: a final refusal, or every attempt used up.

	It may still have reached the gateway (a timeout after filing), so its records are resent only as the same batch.
	"""

	def __init__(self, message: str, *, attempts: int, status: int | None) -> None:
		super().__init__(message)
		self.attempts = attempts
		self.status = status


@dataclass(frozen=True)
class GatewayReply:
	"""A 200 answer: the gateway's JSON body, how many attempts it took, and whether it was a replay."""

	body: dict[str, Any]
	attempts: int
	replayed: bool


def retry_after_seconds(header: str | None) -> float | None:
	"""Read a Retry-After header given in seconds ("1", "2.5"). Anything else (a date, junk) is ignored."""
	if header is None:
		return None
	try:
		seconds = float(header.strip())
	except ValueError:
		return None
	if seconds < 0 or seconds != seconds:  # negative or NaN
		return None
	return min(seconds, MAX_RETRY_AFTER_SECONDS)


class GatewayClient:
	"""A small client for POST /v1/returns/batch."""

	def __init__(
		self,
		base_url: str,
		*,
		max_attempts: int = 5,
		timeout_seconds: float = 10.0,
		backoff_base: float = 0.5,
		backoff_cap: float = 8.0,
		http: httpx.Client | None = None,
		sleep: Callable[[float], None] = time.sleep,
	) -> None:
		"""Set up the client.

		Args:
			base_url: The gateway, e.g. http://127.0.0.1:8099.
			max_attempts: Attempts per batch, the first included.
			timeout_seconds: How long to wait for one answer.
			backoff_base: The first wait when the gateway gives no Retry-After.
			backoff_cap: The longest such wait.
			http: An httpx client to use (tests pass one with a fake transport).
			sleep: How to wait (tests pass one that records instead of sleeping).
		"""
		self.url = f"{base_url.rstrip('/')}/v1/returns/batch"
		self.max_attempts = max_attempts
		self.backoff_base = backoff_base
		self.backoff_cap = backoff_cap
		self.http = http or httpx.Client(timeout=timeout_seconds)
		self.sleep = sleep

	def _backoff(self, attempt: int) -> float:
		"""The wait after a failed attempt when the gateway did not say how long: 0.5, 1, 2, 4, 8, 8 …"""
		return float(min(self.backoff_cap, self.backoff_base * 2 ** (attempt - 1)))

	def post_batch(self, records: list[dict[str, str]], idempotency_key: str) -> GatewayReply:
		"""File one batch, retrying safely.

		Args:
			records: The batch, each {"kra_pin", "period", "paye"} with PAYE as a string.
			idempotency_key: The batch's key; the same on every attempt.

		Returns:
			The gateway's 200 answer.

		Raises:
			GatewayError: The gateway refused the batch for good, or every attempt failed.
		"""
		last_problem = "no attempt made"
		last_status: int | None = None
		for attempt in range(1, self.max_attempts + 1):
			wait = self._backoff(attempt)
			try:
				response = self.http.post(
					self.url, json={"records": records}, headers={"Idempotency-Key": idempotency_key}
				)
			except httpx.TransportError as error:  # timeouts and connection failures: the batch may not have arrived
				last_problem, last_status = f"{type(error).__name__}: {error}", None
			else:
				last_status = response.status_code
				if response.status_code == 200:
					return GatewayReply(
						body=_json_object(response, attempt),
						attempts=attempt,
						replayed=response.headers.get("X-Idempotent-Replay", "").lower() == "true",
					)
				if response.status_code not in RETRYABLE_STATUSES:
					raise GatewayError(
						f"gateway refused the batch with {response.status_code}: {response.text[:200]}",
						attempts=attempt,
						status=response.status_code,
					)
				last_problem = f"gateway answered {response.status_code}"
				asked = retry_after_seconds(response.headers.get("Retry-After"))
				if asked is not None:  # the gateway said how long to wait ("0" included): do as it says
					wait = asked
			if attempt < self.max_attempts:
				self.sleep(wait)
		raise GatewayError(
			f"gave up after {self.max_attempts} attempts; last: {last_problem}",
			attempts=self.max_attempts,
			status=last_status,
		)

	def close(self) -> None:
		"""Close the underlying connections."""
		self.http.close()


def _json_object(response: httpx.Response, attempt: int) -> dict[str, Any]:
	"""The 200 body as a JSON object, or a GatewayError if the gateway sent something else."""
	try:
		body = response.json()
	except ValueError as error:
		raise GatewayError("gateway answered 200 without JSON", attempts=attempt, status=200) from error
	if not isinstance(body, dict):
		raise GatewayError("gateway answered 200 without a JSON object", attempts=attempt, status=200)
	return body
