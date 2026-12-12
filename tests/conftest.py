"""Shared fixtures: the real tax rules, a way to write a variant of them, and a fake gateway."""

from collections.abc import Callable
from pathlib import Path

import pytest

from payroll_pipeline.rules import TaxRules, load_rules
from tests.fakes import FakeGateway

REPO_ROOT = Path(__file__).resolve().parents[1]
RULES_PATH = REPO_ROOT / "config" / "tax_rules.toml"


@pytest.fixture(scope="session")
def rules() -> TaxRules:
	"""The rules in `config/tax_rules.toml`, exactly as the program uses them."""
	return load_rules(RULES_PATH)


@pytest.fixture
def write_rules(tmp_path: Path) -> Callable[[str, str], Path]:
	"""Write a copy of the real rules file with one piece of text replaced, and return its path."""

	def _write(old: str, new: str) -> Path:
		text = RULES_PATH.read_text(encoding="utf-8")
		assert old in text, f"{old!r} is not in the rules file"
		path = tmp_path / "tax_rules.toml"
		path.write_text(text.replace(old, new, 1), encoding="utf-8")
		return path

	return _write


@pytest.fixture
def gateway() -> FakeGateway:
	"""A fresh fake gateway with an empty idempotency store."""
	return FakeGateway()
