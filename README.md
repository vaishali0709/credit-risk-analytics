# Credit card default risk

**Python · pandas · MySQL 8 · Streamlit · scikit-learn**

Two groups of cardholders accounted for almost the same number of October defaults. One group had 14,737 people. The other had just 2,667.

I used six months of repayment history from Taiwan to see how much of that difference remained among customers with similar credit limits.

[One-page portfolio review (PDF)](docs/Credit_Risk_Overview.pdf) · [Open the analysis notebook](notebooks/01_credit_risk_walkthrough.ipynb) · [Run the dashboard](#dashboard)

## What stood out

Of the 30,000 customers, **6,636 defaulted in October 2005 (22.12%)**. Customers with a two-month delay in September (code 2) made up **8.89% of the portfolio** and accounted for **27.79% of all defaults**.

| September repayment code | Customers | October defaults | Default rate |
|---|---:|---:|---:|
| 0 | 14,737 | 1,888 | 12.81% |
| 2 | 2,667 | 1,844 | 69.14% |

I kept code 0 as recorded in the source and compared it with code 2 within each credit-limit band. **The gap persisted in all four credit-limit bands.** Among customers with limits above NT$200,000, for example, the rates were 66.50% for code 2 and 7.45% for code 0.

[See the breakdown by credit limit and the pandas calculation](docs/REFERENCE_RESULTS.md)

[![Portfolio review showing October defaults by repayment status, credit limit and delay frequency](assets/portfolio_review.png)](docs/Credit_Risk_Overview.pdf)

## How many accounts would a team need to review?

A September code 2 flag would have missed **4,792 defaults**. Looking for a delay of at least two months in any of the six months would have flagged 8,380 accounts and missed 2,756 defaults. That broader rule would have added 5,713 accounts to the review queue.

I'd test both rules on later cohorts at the same review capacity. The historical counts tell us how many defaults each rule would have flagged. We still need separate evidence on whether contacting a customer would help.

## How I checked the numbers

I kept the original values in a staging table and separated customer details, outcomes, repayment status, statements and payments. When joining monthly records, I used both customer ID and month to avoid counting a customer multiple times for the same period.

The **local MySQL 8.0.37 integration test passed**. Python and SQL agreed on portfolio totals and the breakdowns by September status and credit limit. The checks also compared individual monthly values against the staging table.

[Validation results](docs/REAL_DATA_VALIDATION.md) · [Final console summary](docs/evidence/mysql_run_summary.json) · [Data dictionary](docs/DATA_DICTIONARY.md) · [Business questions](docs/BUSINESS_SPEC.md)

## Model limitations

A logistic regression baseline scored **0.7064 ROC-AUC** on 6,000 held-out customers. At a threshold of 0.50 it missed 1,008 of 1,327 defaults. The split covers a single historical period. Future performance, fairness and suitability for lending decisions remain open questions.

## Reproduce the analysis

Use a dedicated Python 3.10+ environment and start in the folder containing `pyproject.toml`. Download the [UCI workbook](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), create the `data/raw/` folder, then export the data sheet as CSV and save it as `data/raw/credit_data.csv`. The reader supports the original two header rows. The small synthetic file in `data/sample/` is for unit tests.

### Python

```bash
python -m pip install -e ".[testing]"
python -m pytest -q
python -m credit_risk.verify --input data/raw/credit_data.csv
python -m credit_risk.figures
```

The Python run produces the cleaned files, summaries, model results and a draft brief. It leaves the MySQL stage marked `not_run`. The [notebook](notebooks/01_credit_risk_walkthrough.ipynb) compares three review rules and shows the calculations by credit limit.

### MySQL integration

Use an empty, dedicated `credit_risk_analytics` schema on a local MySQL 8 server. Use a project account with permission to read, insert, create tables, reference foreign keys and create or replace the four project views. The example uses Windows Anaconda Prompt.

```bat
set "MYSQL_USER=credit_analyst"
python -m credit_risk.verify --input data/raw/credit_data.csv --mysql
```

Enter the password at the prompt. The verifier runs the [schema](sql/01_schema.sql) and [view definitions](sql/02_analytical_views.sql), imports the data and writes `outputs/verification_report.json`. It refreshes view definitions before checking for existing rows. The loader stops if the raw table already contains data. After a successful load, use [the analysis queries](sql/03_analysis_and_qa.sql) in Workbench to explore the results without another import.

### Dashboard

The dashboard opens with aggregate results for 30,000 customers. It needs no database credentials or raw CSV. On Windows with Streamlit already installed, extract the folder and double-click `Start_Dashboard.bat`. Keep the console open while using the dashboard.

For a fresh Windows install, open a terminal at the repository root and create a dedicated environment. The dashboard only needs Streamlit.

```bat
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dashboard.txt
.venv\Scripts\python -m streamlit run src/credit_risk/dashboard.py
```

Use the tabs to compare repayment codes, credit limits and repeated delays. Sorting changes the display order. CSV downloads keep the original group order. The PDF button always downloads the published UCI review, even after a local refresh.

The dashboard reads [published aggregate files](docs/evidence/) until the pipeline creates `outputs/portfolio_metrics.json`. Then it checks all three local summaries against the local totals. To refresh, run the Python pipeline in the project environment and reload the page. Keep the raw CSV and generated customer records out of Git.

## Data and license

I-Cheng Yeh (2009), [Default of Credit Card Clients](https://doi.org/10.24432/C55S3H), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The history covers April through September 2005. All amounts are in New Taiwan dollars. I renamed columns and grouped records to calculate the published summaries. The repository excludes individual source records.

[MIT license for the code](LICENSE)
