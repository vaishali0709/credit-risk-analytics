# Validation results

On 20 December 2026, the full verification command completed against a local MySQL 8.0.37 server. The [terminal summary](evidence/mysql_run_summary.json) records the final run. All four stages passed.

## What the run checked

| Stage | Result |
|---|---|
| Source benchmark | All [43 checks](evidence/source_checks.json) passed on the UCI CSV. |
| Python pipeline | The pipeline retained all 30,000 customers and generated the [portfolio totals](evidence/portfolio_metrics.json) and [quality report](evidence/data_quality_report.json). |
| Model | Logistic regression trained on 24,000 customers and scored 6,000 held-out customers. |
| MySQL integration | The load committed. SQL and Python agreed on portfolio totals, the default rate, and customer and default counts by September status and credit-limit band. |

The six tables have two different levels of detail. Joining the three monthly tables on customer ID alone would multiply rows. Use both `client_id` and `month_slot` to align observations.

| Tables | Rows per table | Level of detail |
|---|---:|---|
| `raw_credit_clients`, `customers`, `default_outcomes` | 30,000 | One per customer |
| `repayment_status`, `bill_statements`, `payments` | 180,000 | One per customer per month |

The [verifier](../src/credit_risk/verify.py) checks row counts, six monthly slots, credit limits, outcomes and the monthly values against the source table. The [console excerpt](evidence/mysql_run_summary.json) contains the final status fields. Each local run writes the full check details to `outputs/verification_report.json`.

The earlier Python run also passed nine unit tests, executed the notebook and generated the charts. The verification command runs SQL scripts 01 and 02. The exploratory queries in script 03 and the optional dashboard in a browser were outside the recorded integration test.

## Dashboard checks

The Windows launcher opened the Streamlit dashboard locally. I reviewed the Repayment, Credit limits and Risk frequency tabs in Firefox and checked the descending sort order. The dashboard used the saved UCI summaries. The live MySQL test ran separately.

| Check | Result |
|---|---|
| Counts and rates | All 11 repayment codes, four credit-limit bands and seven delay-frequency groups matched the original 30,000 records. Each tab totals 6,636 defaults. |
| Repayment CSV download | The [downloaded summary](evidence/default_by_repayment_status.csv) matched the packaged file byte for byte. The CSV preserves code order even when the display is sorted by rate. |
| PDF download | The downloaded [one-page review](Credit_Risk_Overview.pdf) matched the packaged file byte for byte. The printed rates agreed with the aggregate results at their displayed precision. |

Three [dashboard tests](../tests/test_dashboard.py) cover totals, sort order and how the dashboard handles inconsistent counts. The export checks above cover the repayment CSV and the PDF. The other two CSV files were checked against the source data without testing their download buttons.

## Data quality

| Check | Observed |
|---|---:|
| Rows | 30,000 |
| Missing cells | 0 |
| Duplicate customer IDs | 0 |
| Invalid default flags | 0 |
| Non-positive credit limits | 0 |
| Non-positive ages | 0 |
| Negative previous-payment entries | 0 |
| Undocumented education codes | 345 |
| Undocumented marital-status codes | 54 |
| Negative bill amount **entries** across six months | 3,932 |

The undocumented categories stay in the raw data and become `Unknown` for descriptive groupings. Negative bill amounts are retained because they can represent adjustments or credits. The dataset alone does not establish the reason for each entry.

## Model performance

The [baseline results](evidence/model_metrics.json) come from a stratified random split of a single period. ROC-AUC was 0.7064, average precision was 0.4919 and the Brier score was 0.1471.

At a threshold of 0.50, the model identified 319 of 1,327 defaults and missed 1,008. It also flagged 136 customers who did not default. The remaining 4,537 were true negatives. A monitoring team would need to weigh missed defaults against review capacity and test on later cohorts before selecting a threshold. Fairness and future performance remain untested.

## Reproducibility

See the [setup instructions](../README.md#reproduce-the-analysis). The CSV used for the Python checks was an export of the UCI workbook with 25 columns. Different CSV exports can have different byte sequences.

CSV SHA-256: `d5f9226c59206c15d5940feb7ac17fb2060bf9cb2cb1b36fb20c096f050b5a56`
