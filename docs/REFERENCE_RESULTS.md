# Historical default rates

See [validation results](REAL_DATA_VALIDATION.md) for data quality and integration checks.

| Metric | Verified |
|---|---:|
| Records / original columns | 30,000 / 25 |
| Default flags=1 / observed rate | 6,636 / 22.12% |
| Duplicate IDs / missing cells | 0 / 0 |
| Undocumented education / marital codes | 345 / 54 |

## September repayment status

| PAY_0 | Customers | Defaults | Default rate |
|---:|---:|---:|---:|
| 0 | 14,737 | 1,888 | 12.81% |
| 2 | 2,667 | 1,844 | 69.14% |

![Default rate by repayment status](../assets/repayment_status.png)

## Credit-limit bands (NT$)

| Range | Customers | Defaults | Default rate |
|---|---:|---:|---:|
| Up to 50K | 7,676 | 2,440 | 31.79% |
| 50K–100K | 4,822 | 1,244 | 25.80% |
| 100K–200K | 7,880 | 1,535 | 19.48% |
| Above 200K | 9,622 | 1,417 | 14.73% |

![Default rate by credit limit](../assets/credit_limit_groups.png)

## Does the gap persist within credit-limit bands?

I compared September status codes 0 and 2 within each band. Each cell shows defaults divided by customers in that group. These two codes cover 17,404 customers. The other codes remain in the portfolio totals.

| Credit limit (NT$) | Code 0 | Code 2 |
|---|---:|---:|
| Up to 50K | 807 / 4,205 (19.19%) | 718 / 1,049 (68.45%) |
| 50K-100K | 379 / 2,721 (13.93%) | 455 / 635 (71.65%) |
| 100K-200K | 397 / 3,719 (10.67%) | 409 / 589 (69.44%) |
| Above 200K | 305 / 4,092 (7.45%) | 262 / 394 (66.50%) |

The higher rate for code 2 appears in every band. Differences in the mix of credit limits alone therefore look unlikely to explain the full gap. Other differences between the groups could still matter.

After running the pipeline, reproduce the comparison in Python from the repository root.

```python
import pandas as pd

df = pd.read_csv("data/processed/credit_clients_clean.csv")
comparison = (
    df[df["pay_0"].isin([0, 2])]
    .groupby(["limit_group", "pay_0"])["default_next_month"]
    .agg(customers="size", defaults="sum", rate="mean")
)
comparison["rate_pct"] = (100 * comparison.pop("rate")).round(2)
print(comparison)
```
