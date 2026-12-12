# Data-quality report - run 1

- File: `payroll_sample.csv` (sha256 `06478ced9c1b1075...`)
- Started: 2026-12-12T09:31:25+00:00
- Line numbers are file lines; the header is line 1.

## Counts

| Rows read | Loaded | Rejected | Duplicates dropped | Conflicts (rows / groups) | Fixes |
| --- | --- | --- | --- | --- | --- |
| 64 | 47 | 11 | 2 | 4 / 2 | 5 |

Loaded = 47 new + 0 already stored unchanged.

Check: 64 read = 47 + 11 + 2 + 4 -> every row is accounted for.

## Fixed by cleaning

| Line | Field | Before | After | Rule |
| --- | --- | --- | --- | --- |
| 5 | period | Aug 2026 | 2026-08 | rewrite the period as YYYY-MM |
| 6 | gross_salary | KES 62,000 | 62000 | drop the currency prefix and thousands commas |
| 9 | kra_pin | a881836553q | A881836553Q | trim spaces and uppercase the PIN |
| 12 | kra_pin |  P625763863X  | P625763863X | trim spaces and uppercase the PIN |
| 18 | period | 09/2026 | 2026-09 | rewrite the period as YYYY-MM |

## Duplicates dropped

| Line | Repeat of line | Other fields that differ |
| --- | --- | --- |
| 62 | 22 | none |
| 63 | 35 | none |

## Rejected rows

| Line | Reasons |
| --- | --- |
| 4 | KRA PIN 'A12345678' is not valid: expected A or P, 9 digits, then a capital letter |
| 7 | gross salary -45000 must be above zero |
| 10 | period 2026-13 has month 13, which does not exist |
| 24 | KRA PIN 'B1234567890C' is not valid: expected A or P, 9 digits, then a capital letter |
| 27 | gross salary is missing |
| 32 | period 2027-01 is outside the 2026 tax year |
| 37 | KRA PIN '12345678901' is not valid: expected A or P, 9 digits, then a capital letter |
| 40 | gross salary 'abc' is not a number |
| 46 | KRA PIN is missing |
| 49 | period is missing |
| 54 | gross salary 0 must be above zero |

## Conflicts held for review

| Line | KRA PIN | Period | Gross | Reason |
| --- | --- | --- | --- | --- |
| 42 | P126478448V | 2026-09 | 85000 | P126478448V 2026-09 appears with different gross salaries (line 42: 85000, line 64: 93500); not loaded |
| 52 | A104615284S | 2026-10 | 35000 | A104615284S 2026-10 appears with different gross salaries (line 52: 35000, line 65: 38500); not loaded |
| 64 | P126478448V | 2026-09 | 93500 | P126478448V 2026-09 appears with different gross salaries (line 42: 85000, line 64: 93500); not loaded |
| 65 | A104615284S | 2026-10 | 38500 | A104615284S 2026-10 appears with different gross salaries (line 52: 35000, line 65: 38500); not loaded |

## Filing with the gateway

| Batch | Key | Status | Attempts | Receipt | Accepted | Rejected | Replayed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | d5bbe69b3fc4... | processed | 1 | RCPT-00001 | 10 | 0 | no |
| 2 | c9509545d04b... | processed | 1 | RCPT-00002 | 10 | 0 | no |
| 3 | ee537b9eb8bc... | processed | 2 | RCPT-00003 | 10 | 0 | no |
| 4 | c9a99be81995... | processed | 1 | RCPT-00004 | 10 | 0 | no |
| 5 | 53ef62f96738... | processed | 2 | RCPT-00005 | 7 | 0 | no |

Records the gateway rejected or that could not be sent:

None.
