"""Monthly PAYE from gross pay, using only the rules in `config/tax_rules.toml` (D-0002).

The order is fixed, and reproduces the brief's four examples to the cent:

1. NSSF, SHIF and the housing levy are each rounded half up to the cent.
2. Taxable pay = gross - those three rounded deductions, never below zero.
3. The band rates are applied to taxable pay exactly, with no rounding inside.
4. PAYE = tax - personal relief, never below zero, rounded half up once.

Every function is pure: same input, same output, no files, no clock.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from payroll_pipeline.rules import Band, TaxRules

CENT = Decimal("0.01")
ZERO = Decimal("0")


def round_cents(amount: Decimal) -> Decimal:
	"""Round to the cent, half up (2.345 → 2.35), as the brief asks; Python's default would give 2.34."""
	return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def nssf(gross: Decimal, rules: TaxRules) -> Decimal:
	"""Employee NSSF: a share of gross, capped."""
	return round_cents(min(gross * rules.nssf_rate, rules.nssf_cap))


def shif(gross: Decimal, rules: TaxRules) -> Decimal:
	"""SHIF: a share of gross, never below the minimum."""
	return round_cents(max(gross * rules.shif_rate, rules.shif_minimum))


def housing_levy(gross: Decimal, rules: TaxRules) -> Decimal:
	"""Housing levy: a share of gross."""
	return round_cents(gross * rules.housing_levy_rate)


def tax_on_taxable_pay(taxable_pay: Decimal, bands: tuple[Band, ...]) -> Decimal:
	"""Apply the bands to taxable pay, lowest band first, without rounding.

	Each band taxes the slice of pay it covers; whatever is left moves up to the next band.
	Example with the brief's bands: 30,000 → 24,000 x 10% + 6,000 x 25% = 3,900.
	"""
	tax = ZERO
	left = taxable_pay
	for band in bands:
		if left <= 0:
			break
		taxed_here = left if band.width is None else min(left, band.width)
		tax += taxed_here * band.rate
		left -= taxed_here
	return tax


@dataclass(frozen=True)
class PayeBreakdown:
	"""Every step of one employee's monthly calculation, each a Decimal rounded to the cent."""

	gross: Decimal
	nssf: Decimal
	shif: Decimal
	housing_levy: Decimal
	taxable_pay: Decimal
	tax_before_relief: Decimal
	paye: Decimal


def calculate_paye(gross: Decimal, rules: TaxRules) -> PayeBreakdown:
	"""Calculate the deductions, taxable pay, tax and PAYE for one month's gross pay.

	Args:
		gross: Gross monthly pay in KES, zero or more, with at most two decimal places (validation rejects
			anything else before this point, D-0003).
		rules: The loaded tax rules.

	Returns:
		The full breakdown, every amount rounded to the cent.

	Raises:
		ValueError: Gross pay is negative (validation should have rejected the row before this point).
	"""
	if gross < 0:
		raise ValueError(f"gross pay cannot be negative, got {gross}")
	nssf_amount = nssf(gross, rules)
	shif_amount = shif(gross, rules)
	levy_amount = housing_levy(gross, rules)
	taxable_pay = max(gross - nssf_amount - shif_amount - levy_amount, ZERO)
	tax = tax_on_taxable_pay(taxable_pay, rules.bands)
	return PayeBreakdown(
		gross=round_cents(gross),
		nssf=nssf_amount,
		shif=shif_amount,
		housing_levy=levy_amount,
		taxable_pay=round_cents(taxable_pay),
		tax_before_relief=round_cents(tax),
		paye=round_cents(max(tax - rules.personal_relief, ZERO)),
	)
