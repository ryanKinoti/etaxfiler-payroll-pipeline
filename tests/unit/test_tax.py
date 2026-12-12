"""The PAYE calculation (D-0002). Expected values come from the brief or are worked by hand in the comments."""

from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

import pytest

from payroll_pipeline.rules import TaxRules, load_rules
from payroll_pipeline.tax import (
	calculate_paye,
	housing_levy,
	nssf,
	round_cents,
	shif,
	tax_on_taxable_pay,
)

D = Decimal


# ── The brief's four examples: every column must match to the cent ──────────


@pytest.mark.parametrize(
	("gross", "nssf_amount", "shif_amount", "levy", "taxable", "tax", "paye"),
	[
		("20000.00", "1200.00", "550.00", "300.00", "17950.00", "1795.00", "0.00"),
		("30000.00", "1800.00", "825.00", "450.00", "26925.00", "3131.25", "731.25"),
		("85000.00", "4320.00", "2337.50", "1275.00", "77067.50", "17903.60", "15503.60"),
		("1000000.00", "4320.00", "27500.00", "15000.00", "953180.00", "295896.35", "293496.35"),
	],
)
def test_the_briefs_examples_match_to_the_cent(
	rules: TaxRules, gross: str, nssf_amount: str, shif_amount: str, levy: str, taxable: str, tax: str, paye: str
) -> None:
	result = calculate_paye(D(gross), rules)

	assert result.nssf == D(nssf_amount)
	assert result.shif == D(shif_amount)
	assert result.housing_levy == D(levy)
	assert result.taxable_pay == D(taxable)
	assert result.tax_before_relief == D(tax)
	assert result.paye == D(paye)


# ── Band boundaries, fed straight in as taxable pay ──────────────────────────
# Bands start at 0, 24,000, 32,333 (24,000 + 8,333), 500,000 (+ 467,667) and 800,000 (+ 300,000).


@pytest.mark.parametrize(
	("taxable", "expected_tax"),
	[
		("0", "0"),
		("23999.99", "2399.999"),  # 23,999.99 x 10%
		("24000", "2400.00"),  # the whole first band
		("24000.01", "2400.0025"),  # + 0.01 x 25%
		("32333", "4483.25"),  # 2,400 + 8,333 x 25%
		("32333.01", "4483.253"),  # + 0.01 x 30%
		("500000", "144783.35"),  # 4,483.25 + 467,667 x 30%
		("500000.01", "144783.35325"),  # + 0.01 x 32.5%
		("800000", "242283.35"),  # 144,783.35 + 300,000 x 32.5%
		("800000.01", "242283.3535"),  # + 0.01 x 35%
	],
)
def test_each_band_boundary_and_one_cent_either_side(rules: TaxRules, taxable: str, expected_tax: str) -> None:
	assert tax_on_taxable_pay(D(taxable), rules.bands) == D(expected_tax)


# ── Each deduction's own rule ────────────────────────────────────────────────


def test_nssf_is_six_percent_up_to_the_cap(rules: TaxRules) -> None:
	assert nssf(D("72000.00"), rules) == D("4320.00")  # exactly at the cap: 72,000 x 6%
	assert nssf(D("71000.00"), rules) == D("4260.00")  # below the cap
	assert nssf(D("72000.01"), rules) == D("4320.00")  # above the cap: capped


def test_shif_never_drops_below_its_minimum(rules: TaxRules) -> None:
	assert shif(D("10000.00"), rules) == D("300.00")  # 275.00 → raised to 300
	assert shif(D("10909.09"), rules) == D("300.00")  # 299.999975 → 300
	assert shif(D("10909.28"), rules) == D("300.01")  # 300.0052 → 300.01


def test_housing_levy_rounds_half_up(rules: TaxRules) -> None:
	# 3.00 x 1.5% = 0.045: half up gives 0.05 (banker's rounding would give 0.04).
	assert housing_levy(D("3.00"), rules) == D("0.05")


@pytest.mark.parametrize(
	("amount", "expected"),
	[("2.345", "2.35"), ("2.335", "2.34"), ("2.3449", "2.34"), ("-2.345", "-2.35"), ("7", "7.00")],
)
def test_round_cents_is_half_up(amount: str, expected: str) -> None:
	assert round_cents(D(amount)) == D(expected)


# ── Floors and guards ────────────────────────────────────────────────────────


def test_taxable_pay_never_goes_below_zero(rules: TaxRules) -> None:
	# 300 - (18.00 NSSF + 300.00 SHIF + 4.50 levy) would be -22.50.
	result = calculate_paye(D("300"), rules)

	assert result.taxable_pay == D("0.00")
	assert result.tax_before_relief == D("0.00")
	assert result.paye == D("0.00")


def test_paye_never_goes_below_zero_when_relief_exceeds_tax(rules: TaxRules) -> None:
	# 10,000 - 600 - 300 - 150 = 8,950 taxable → 895 tax, less than the 2,400 relief.
	assert calculate_paye(D("10000"), rules).paye == D("0.00")


def test_a_worked_case_just_above_the_nssf_cap(rules: TaxRules) -> None:
	# 72,000.01: NSSF 4,320.00 · SHIF 1,980.00 · levy 1,080.00 → taxable 64,620.01
	# tax = 2,400 + 2,083.25 + (64,620.01 - 32,333) x 30% = 14,169.353 → 14,169.35; PAYE 11,769.35
	result = calculate_paye(D("72000.01"), rules)

	assert result.taxable_pay == D("64620.01")
	assert result.tax_before_relief == D("14169.35")
	assert result.paye == D("11769.35")


def test_taxable_pay_subtracts_the_rounded_deductions(rules: TaxRules) -> None:
	# 20,001.75: NSSF 1,200.105 -> 1,200.11 · SHIF 550.048125 -> 550.05 · levy 300.02625 -> 300.03
	# Rounded first (D-0002): 20,001.75 - 2,050.19 = 17,951.56.
	# Subtracting the unrounded 2,050.179375 would give 17,951.570625 -> 17,951.57 instead.
	result = calculate_paye(D("20001.75"), rules)

	assert (result.nssf, result.shif, result.housing_levy) == (D("1200.11"), D("550.05"), D("300.03"))
	assert result.taxable_pay == D("17951.56")


def test_paye_is_rounded_half_up(rules: TaxRules) -> None:
	# 26,741.42: NSSF 1,604.4852 -> 1,604.49 · SHIF 735.38905 -> 735.39 · levy 401.1213 -> 401.12
	# taxable 24,000.42 -> tax 2,400 + 0.42 x 25% = 2,400.105 -> PAYE 0.105 -> 0.11
	# (cutting or banker's rounding would give 0.10).
	result = calculate_paye(D("26741.42"), rules)

	assert result.taxable_pay == D("24000.42")
	assert result.tax_before_relief == D("2400.11")
	assert result.paye == D("0.11")


def test_negative_gross_is_refused(rules: TaxRules) -> None:
	with pytest.raises(ValueError, match="cannot be negative"):
		calculate_paye(D("-1"), rules)


def test_amounts_are_exact_decimals_not_floats(rules: TaxRules) -> None:
	result = calculate_paye(D("85000"), rules)

	assert all(isinstance(value, Decimal) for value in vars(result).values())


# ── The config file drives the calculation ───────────────────────────────────


def test_changing_a_rate_in_the_config_changes_the_result(write_rules: Callable[[str, str], Path]) -> None:
	path = write_rules('rate = "0.0275"', 'rate = "0.03"')

	assert shif(D("30000"), load_rules(path)) == D("900.00")
