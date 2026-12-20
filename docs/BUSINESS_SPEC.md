# Decision-oriented analytics specification

## Objective
Show how an analyst can turn a vaguely stated credit-risk question into measurable, reproducible, reviewed portfolio indicators.

## Stakeholder questions and precise metrics
| Business question | Metric definition | Grain | Guardrail |
|---|---|---|---|
| How large is the portfolio? | COUNT(DISTINCT client_id) | 1 record per client | unique IDs; source vs DB reconciliation |
| What is the observed historical default rate? | SUM(default_next_month)/COUNT(client_id) | one outcome per client, Oct 2005 | never present as an individual prediction |
| Which repayment-history groups are elevated? | same rate grouped by September repayment code | client-by-September status | display denominators; small groups n<100 caution |
| Is credit limit associated with default? | same rate within four predefined credit-limit bands | client by band | association ≠ causation; selection effects possible |
| Does repeated delinquency matter? | count of observed months with repayment code >=2 | client across six months | does not establish exact unpaid balances |
| Is the data usable? | duplicate ID, missing, out-of-range flags, child-table row counts | source and relational tables | no silent deletion |

## Acceptance criteria
- Exact source has 30,000 customers and 6,636 defaults (22.12%), 25 original columns.
- Staging table has 30,000 rows; each month-level MySQL table has 180,000 rows; default and customer tables have 30,000 each.
- Python `portfolio_metrics.json` agrees with MySQL `v_portfolio_kpis`.
- SQL code uses CTE, LAG, window ranking, index and EXPLAIN to show query reasoning.
- Baseline classification is explicitly exploratory with a fixed stratified split; evaluation includes ROC-AUC, average precision, Brier score and threshold confusion matrix. No deployment claim.
- Data source, historical period, CC BY 4.0 attribution and missing fraud/AML labels are explicit.
- Output AI prompt includes only aggregate, traceable results and requires human review.

## Non-goals
No credit approval automation, individual customer ranking for operational use, regulatory compliance certificate, estimates of profitability/margins, fraud detection, or promises of future loan performance.
