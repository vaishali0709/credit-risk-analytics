"""Auditable portfolio aggregates, no individual credit decision automation."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd


def grouped_default_rate(df: pd.DataFrame, column: str) -> pd.DataFrame:
    tmp = (df.groupby(column, observed=True, dropna=False)["default_next_month"]
             .agg(customers="count", defaults="sum", default_rate="mean").reset_index())
    tmp["default_rate_pct"] = (100 * tmp["default_rate"]).round(2)
    tmp["small_group_caution"] = tmp["customers"] < 100
    return tmp


def portfolio_metrics(df: pd.DataFrame) -> dict:
    n = len(df)
    if not n:
        raise ValueError("Empty dataset")
    return {
        "customers": n,
        "defaults": int(df["default_next_month"].sum()),
        "default_rate_pct": round(float(100 * df["default_next_month"].mean()), 2),
        "average_credit_limit_ntd": round(float(df["credit_limit_ntd"].mean()), 2),
        "median_credit_limit_ntd": float(df["credit_limit_ntd"].median()),
        "two_plus_month_delay_customers_sept": int(df["delayed_2plus_sept"].sum()),
        "customers_with_any_2plus_delay": int(df["any_2plus_delay"].sum()),
        "dataset_period": "April–September 2005; target next month (October 2005)",
        "currency": "NTD",
        "scope_note": "Historical consumer credit data from Taiwan. Merchant transactions and fraud or AML labels are unavailable.",
    }


def write_analytics(df: pd.DataFrame, output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    metrics = portfolio_metrics(df)
    (output_dir / "portfolio_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    groups = {
        "default_by_repayment_status": "pay_0",
        "default_by_credit_limit": "limit_group",
        "default_by_delay_frequency": "n_months_2plus_delay",
        "default_by_education": "education_group",
        "default_by_marriage": "marriage_group",
    }
    for filename, col in groups.items():
        grouped_default_rate(df, col).to_csv(output_dir / f"{filename}.csv", index=False)
    by_outcome = (df.groupby("default_next_month")["credit_limit_ntd"]
                    .agg(customers="count", mean_credit_limit="mean", median_credit_limit="median")
                    .reset_index())
    by_outcome.to_csv(output_dir / "credit_limit_by_outcome.csv", index=False)
    return metrics
