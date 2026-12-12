"""Run the provided mock gateway on another address, without editing it (D-0005, D-0007).

`tools/mock_gateway.py` is the assessment's file and always listens on 127.0.0.1:8099. Two places need it elsewhere:
inside Docker another container cannot reach 127.0.0.1, and tests want a free port so they never clash with a copy
already running. This launcher loads the provided request handler as it is and serves it on the address given.

	uv run python tools/serve_mock_gateway.py --host 0.0.0.0 --port 8099
"""

import argparse
import importlib.util
from http.server import HTTPServer
from pathlib import Path
from typing import Any

PROVIDED = Path(__file__).with_name("mock_gateway.py")


def load_provided_gateway() -> Any:
	"""Import tools/mock_gateway.py by path, untouched."""
	spec = importlib.util.spec_from_file_location("mock_gateway", PROVIDED)
	assert spec is not None and spec.loader is not None
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


def main() -> None:
	"""Parse the address and serve until stopped."""
	parser = argparse.ArgumentParser(description="Serve the provided mock gateway on a chosen address.")
	parser.add_argument("--host", default="127.0.0.1")
	parser.add_argument("--port", type=int, default=8099)
	options = parser.parse_args()
	gateway = load_provided_gateway()
	server = HTTPServer((options.host, options.port), gateway.H)  # the same server class the provided file uses
	print(f"Mock gateway on http://{options.host}:{server.server_port}", flush=True)
	server.serve_forever()


if __name__ == "__main__":
	main()
