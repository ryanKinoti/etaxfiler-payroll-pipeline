---
id: D-0002
title: Keep tax rules in TOML as strings; round each deduction, then PAYE once
status: proposed
date: 2026-12-12
proposed_by: Claude Code (Opus 5.5)
approved_in_chat: 2026-12-11
accepted:
supersedes: []
related: []
tags: [tax, money]
confidence: high
revisit_when: Etaxfiler answers that rounding works differently, or a reviewer case is off by a cent
---

# D-0002 — Keep tax rules in TOML as strings; round each deduction, then PAYE once

## Context and Problem Statement

The brief asks for its rates to live in one config file or module, decimals not floats, and PAYE and each deduction
rounded half up to 2 places. It does not say whether taxable pay uses the rounded deductions, or when tax is rounded.

## Decision Drivers

- Results must match the brief's four examples, and band boundaries, to the cent.
- A rate change (a likely live-interview task) must not touch code.

## Considered Options

1. `config/tax_rules.toml` with every number written as a string, loaded into a frozen dataclass of `Decimal`.
2. A Python module of `Decimal` constants.
3. TOML with plain numbers.

## Decision Outcome

**Chosen option:** 1, because changing a rate is a one-line config edit, and strings keep the exact value — a plain
TOML number loads as a float (`0.0275` is not exact), which option 3 would leak into the maths.

**The calculation order:**

1. NSSF = 6% of gross, capped at 4,320; SHIF = 2.75% of gross, minimum 300; housing levy = 1.5% of gross —
   each rounded half up to the cent.
2. Taxable pay = gross − the three rounded deductions, never below 0.
3. Tax = the band rates applied exactly to taxable pay (bands start at 0, 24,000, 32,333, 500,000, 800,000).
4. PAYE = max(0, tax − 2,400 relief), rounded half up once. Tax before relief is shown rounded.

**Confidence:** high — this order reproduces all four examples to the cent (checked with a probe on 2026-12-11).

### Consequences

- Good, because the band function takes taxable pay, so boundary tests feed 24,000, 32,333, 500,000 and 800,000
  straight in.
- Bad, because the cent-level reading of "round each deduction" is our interpretation; written in the README.

### Confirmation

Unit tests: the four examples, each band boundary and ±0.01 around it, the NSSF cap, the SHIF minimum, taxable pay
floored at 0, PAYE floored at 0.

## More Information

> **DISCLAIMER NOTE:** rounding tax only once (not per band) follows "Round PAYE … half up". Relief is a whole
> number, so rounding before or after subtracting it gives the same result.
