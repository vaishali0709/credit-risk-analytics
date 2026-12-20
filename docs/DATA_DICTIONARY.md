# Data dictionary and encoding decisions

**Source:** I-Cheng Yeh (2009). *Default of Credit Card Clients*. UCI Machine Learning Repository. DOI: https://doi.org/10.24432/C55S3H. License: CC BY 4.0.

## Original source columns (25)
- `ID`: record / client identifier. Does not identify a real person in this project.
- `LIMIT_BAL`: assigned credit limit in New Taiwan Dollars (NT$), not balance currently owed.
- `SEX`: coded as 1=male, 2=female in the historical dataset; sensitive attribute, excluded from default model.
- `EDUCATION`: 1=graduate school, 2=university, 3=high school, 4=others; 0,5,6 are not documented in the UCI codebook. Preserve original; map undocumented to `Unknown` for descriptive reporting only.
- `MARRIAGE`: 1=married, 2=single, 3=others; 0 undocumented. Preserve original.
- `AGE`: age in years; excluded from baseline model.
- `PAY_0`, `PAY_2`, `PAY_3`, `PAY_4`, `PAY_5`, `PAY_6`: September to April 2005 repayment status, in reverse chronological order. The missing `PAY_1` is **by design**, not a processing error.
- Repayment status `>=2` means at least two months of payment delay; negative codes and 0/1 should not receive unsupported exact labels. This project stores source codes as-is, using `>=2` only as a defensible, documented indicator.
- `BILL_AMT1`–`BILL_AMT6`: billed statement amounts for September, August, July, June, May, April 2005 (NT$). **Negative bills are not automatically errors**; can reflect credits/adjustments.
- `PAY_AMT1`–`PAY_AMT6`: past payments reported for those same months (NT$). Do not presume `PAY_AMT1` is the settlement of `BILL_AMT1` or subtract them to reconstruct balances.
- `default payment next month`: 1=recorded next-month default; 0=non-default, target evaluated for October 2005.

## Canonical names
`ID` → `client_id`; `LIMIT_BAL` → `credit_limit_ntd`; `AGE` → `age_years`; `PAY_0` → `pay_0`; `BILL_AMT1` → `bill_amt1`; target → `default_next_month`.

## Five normalized MySQL tables
`customers`, `repayment_status`, `bill_statements`, `payments`, `default_outcomes`.
A sixth table `raw_credit_clients` holds the 25 unchanged source fields (apart from column naming) for audit/reconciliation.

All monthly tables use `month_slot` (1=Sep, 2=Aug, ... 6=Apr) and `observation_month` (2005-09-01 to 2005-04-01). **They are monthly summary records, not individual transactions.**

## Data-quality policy
Blocking: duplicate `client_id`, missing values, target not in {0,1}, nonpositive credit limit or age.
Warnings retained: unknown education/marital codes, negative bills, negative payments, unusual repayment statuses. Unusual data are reviewed, never quietly dropped or imputed.

## Scope limitations
Not a merchant, corporate card, fraud, AML, unit economics or financial regulatory compliance dataset. It cannot prove that increasing a customer's credit limit lowers their probability of default. Demographics may correlate with outcomes; this project is not a fairness certification.
