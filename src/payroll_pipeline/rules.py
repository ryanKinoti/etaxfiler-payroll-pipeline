"""Load the tax rules from `config/tax_rules.toml` into exact, read-only values (D-0002).

The file is the only place a rate lives. Loading is strict: an amount written as a TOML number is refused,
because TOML numbers load as floats and floats cannot hold amounts like 0.0275 exactly.
"""

import tomllib
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


class RulesError(ValueError):
	"""Raised when the rules file is missing a value or holds one the calculation cannot use."""


@dataclass(frozen=True)
class Band:
	"""One tax band: `rate` applies to the next `width` of taxable pay; no width means "everything above"."""

	width: Decimal | None
	rate: Decimal


@dataclass(frozen=True)
class TaxRules:
	"""Every number the PAYE calculation needs."""

	tax_year: int
	nssf_rate: Decimal
	nssf_cap: Decimal
	shif_rate: Decimal
	shif_minimum: Decimal
	housing_levy_rate: Decimal
	personal_relief: Decimal
	bands: tuple[Band, ...]


def _section(data: dict[str, Any], name: str) -> dict[str, Any]:
	"""Return a table of the rules file, or fail naming it."""
	section = data.get(name)
	if not isinstance(section, dict):
		raise RulesError(f"[{name}] is missing")
	return section


def _amount(section: dict[str, Any], key: str, where: str) -> Decimal:
	"""Read one amount or rate, which must be a string holding a number of zero or more."""
	raw = section.get(key)
	if not isinstance(raw, str):
		raise RulesError(f'{where}.{key} must be a quoted number such as "0.06", got {raw!r}')
	try:
		value = Decimal(raw)
	except InvalidOperation as error:
		raise RulesError(f"{where}.{key} is not a number: {raw!r}") from error
	if not value.is_finite() or value < 0:
		raise RulesError(f"{where}.{key} must be zero or more, got {raw!r}")
	return value


def _rate(section: dict[str, Any], key: str, where: str) -> Decimal:
	"""Read a rate, which must lie between 0 and 1."""
	value = _amount(section, key, where)
	if value > 1:
		raise RulesError(f"{where}.{key} is a rate and must be 1 or less, got {value}")
	return value


def _bands(paye: dict[str, Any]) -> tuple[Band, ...]:
	"""Read the bands: every one but the last has a width above zero; only the last is open-ended."""
	raw_bands = paye.get("bands")
	if not isinstance(raw_bands, list) or not raw_bands:
		raise RulesError("[[paye.bands]] must list at least one band")
	bands: list[Band] = []
	for number, raw in enumerate(raw_bands, start=1):
		where = f"paye.bands[{number}]"
		if not isinstance(raw, dict):
			raise RulesError(f"{where} must be a table with a rate")
		is_last = number == len(raw_bands)
		if is_last:
			if "width" in raw:
				raise RulesError(f"{where} is the last band and must have no width: it takes all the rest")
			width = None
		else:
			width = _amount(raw, "width", where)
			if width == 0:
				raise RulesError(f"{where}.width must be above zero")
		bands.append(Band(width=width, rate=_rate(raw, "rate", where)))
	return tuple(bands)


def load_rules(path: Path) -> TaxRules:
	"""Read and check the rules file.

	Args:
		path: The TOML file, normally `config/tax_rules.toml`.

	Returns:
		The rules, as exact decimals.

	Raises:
		RulesError: The file is missing, not valid TOML, or holds a value the calculation cannot use.
	"""
	try:
		data = tomllib.loads(path.read_text(encoding="utf-8"))
	except FileNotFoundError as error:
		raise RulesError(f"tax rules file not found: {path}") from error
	except tomllib.TOMLDecodeError as error:
		raise RulesError(f"tax rules file is not valid TOML: {error}") from error

	tax_year = data.get("tax_year")
	if not isinstance(tax_year, int) or isinstance(tax_year, bool):
		raise RulesError(f"tax_year must be a whole number such as 2026, got {tax_year!r}")

	nssf = _section(data, "nssf")
	shif = _section(data, "shif")
	housing_levy = _section(data, "housing_levy")
	paye = _section(data, "paye")
	return TaxRules(
		tax_year=tax_year,
		nssf_rate=_rate(nssf, "rate", "nssf"),
		nssf_cap=_amount(nssf, "cap", "nssf"),
		shif_rate=_rate(shif, "rate", "shif"),
		shif_minimum=_amount(shif, "minimum", "shif"),
		housing_levy_rate=_rate(housing_levy, "rate", "housing_levy"),
		personal_relief=_amount(paye, "personal_relief", "paye"),
		bands=_bands(paye),
	)
