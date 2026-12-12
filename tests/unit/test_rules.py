"""Loading the tax rules is strict: every amount exact, every mistake named (D-0002)."""

from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

import pytest

from payroll_pipeline.rules import Band, RulesError, TaxRules, load_rules

WriteRules = Callable[[str, str], Path]


def test_the_project_rules_load_as_exact_decimals(rules: TaxRules) -> None:
	assert rules.tax_year == 2026
	assert rules.nssf_rate == Decimal("0.06")
	assert rules.nssf_cap == Decimal("4320")
	assert rules.shif_rate == Decimal("0.0275")
	assert rules.shif_minimum == Decimal("300")
	assert rules.housing_levy_rate == Decimal("0.015")
	assert rules.personal_relief == Decimal("2400")
	assert rules.bands == (
		Band(Decimal("24000"), Decimal("0.10")),
		Band(Decimal("8333"), Decimal("0.25")),
		Band(Decimal("467667"), Decimal("0.30")),
		Band(Decimal("300000"), Decimal("0.325")),
		Band(None, Decimal("0.35")),
	)


@pytest.mark.parametrize(
	("old", "new", "message"),
	[
		('rate = "0.06"', "rate = 0.06", r"nssf\.rate must be a quoted number"),  # a float sneaking in
		('cap = "4320"', 'cap = "lots"', r"nssf\.cap is not a number"),
		('cap = "4320"', 'cap = "-1"', r"nssf\.cap must be zero or more"),
		('cap = "4320"', 'cap = "NaN"', r"nssf\.cap must be zero or more"),
		('rate = "0.015"', 'rate = "1.5"', r"housing_levy\.rate is a rate and must be 1 or less"),
		("tax_year = 2026", 'tax_year = "2026"', r"tax_year must be a whole number"),
		("tax_year = 2026", "tax_year = true", r"tax_year must be a whole number"),  # bool is an int in Python
		('width = "8333"', 'width = "0"', r"paye\.bands\[2\]\.width must be above zero"),
		('width = "8333"\n', "", r"paye\.bands\[2\]\.width must be a quoted number"),
		(
			'[[paye.bands]]\nrate = "0.35"',
			'[[paye.bands]]\nwidth = "1"\nrate = "0.35"',
			r"last band and must have no width",
		),
		("[shif]", "[shif_renamed]", r"\[shif\] is missing"),
		("[nssf]", "[nssf", r"not valid TOML"),
	],
)
def test_a_bad_value_is_refused_with_its_name(write_rules: WriteRules, old: str, new: str, message: str) -> None:
	with pytest.raises(RulesError, match=message):
		load_rules(write_rules(old, new))


def test_no_bands_is_refused(tmp_path: Path) -> None:
	path = tmp_path / "rules.toml"
	path.write_text(
		'tax_year = 2026\n[nssf]\nrate = "0.06"\ncap = "4320"\n[shif]\nrate = "0.0275"\nminimum = "300"\n'
		'[housing_levy]\nrate = "0.015"\n[paye]\npersonal_relief = "2400"\n',
		encoding="utf-8",
	)

	with pytest.raises(RulesError, match=r"must list at least one band"):
		load_rules(path)


def test_a_band_that_is_not_a_table_is_refused(tmp_path: Path) -> None:
	path = tmp_path / "rules.toml"
	path.write_text(
		'tax_year = 2026\n[nssf]\nrate = "0.06"\ncap = "4320"\n[shif]\nrate = "0.0275"\nminimum = "300"\n'
		'[housing_levy]\nrate = "0.015"\n[paye]\npersonal_relief = "2400"\nbands = ["0.10"]\n',
		encoding="utf-8",
	)

	with pytest.raises(RulesError, match=r"paye\.bands\[1\] must be a table with a rate"):
		load_rules(path)


def test_a_missing_file_is_named(tmp_path: Path) -> None:
	with pytest.raises(RulesError, match="tax rules file not found"):
		load_rules(tmp_path / "nowhere.toml")
