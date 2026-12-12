"""Test doubles shared by several test files."""

import json

import httpx

from payroll_pipeline.gateway.client import GatewayClient


class FakeGateway:
	"""Behaves like the provided gateway's idempotency store, and can be told to fail in chosen ways.

	- `down`: answer 503 to everything (nothing is filed).
	- `ambiguous`: file the batch, then lose every answer (a timeout after filing), replays included.
	- `reject_pin`: reject every record with this PIN, per record, as the real gateway does.
	"""

	def __init__(self) -> None:
		self.store: dict[str, dict[str, object]] = {}
		self.calls: list[tuple[str, list[dict[str, str]]]] = []
		self.down = False
		self.ambiguous = False
		self.reject_pin: str | None = None
		self.filed: list[tuple[str, str]] = []  # (PIN, period) of every record filed, repeats included

	def __call__(self, request: httpx.Request) -> httpx.Response:
		key = request.headers["Idempotency-Key"]
		records = json.loads(request.content)["records"]
		self.calls.append((key, records))
		if self.down:
			return httpx.Response(503, json={"error": "temporarily unavailable"})
		replay = key in self.store
		if not replay:
			self._file(key, records)
		if self.ambiguous:
			raise httpx.ReadTimeout("filed, but the answer was lost")
		headers = {"X-Idempotent-Replay": "true"} if replay else None
		return httpx.Response(200, json=self.store[key], headers=headers)

	def _file(self, key: str, records: list[dict[str, str]]) -> None:
		"""Process a new key once and remember the answer, as the real gateway does."""
		rejected = [
			{"index": index, "reason": "invalid kra_pin"}
			for index, record in enumerate(records)
			if record["kra_pin"] == self.reject_pin
		]
		self.store[key] = {
			"accepted": len(records) - len(rejected),
			"rejected": rejected,
			"receipt": f"RCPT-{len(self.store) + 1:05d}",
		}
		self.filed.extend((record["kra_pin"], record["period"]) for record in records)


def fake_client(gateway: FakeGateway) -> GatewayClient:
	"""A real GatewayClient whose requests go to the fake, and whose waits are skipped."""
	return GatewayClient(
		"http://gateway.test", http=httpx.Client(transport=httpx.MockTransport(gateway)), sleep=lambda _: None
	)
