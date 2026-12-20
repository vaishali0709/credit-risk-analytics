"""Exploratory logistic regression baseline; NOT a lending decision system."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss,
                             confusion_matrix, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from .data import PAY_STATUS_COLS, BILL_COLS, PAYMENT_COLS

FEATURES = ["credit_limit_ntd", *PAY_STATUS_COLS, *BILL_COLS, *PAYMENT_COLS]


def train_and_evaluate(csv: str | Path, output_dir: str | Path) -> dict:
    frame = pd.read_csv(csv)
    if len(frame) < 50 or frame["default_next_month"].nunique() != 2:
        raise ValueError("Use official 30,000-row dataset; sample is insufficient for model evaluation")
    x, y = frame[FEATURES], frame["default_next_month"].astype(int)
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.20, stratify=y, random_state=42)
    # Do NOT train on ID, the target, or unneeded sensitive demographic labels.
    model = Pipeline([
        ("scale", ColumnTransformer([
            ("numbers", Pipeline([
                ("impute", SimpleImputer(strategy="median")),
                ("scale", StandardScaler())
            ]), FEATURES)
        ])),
        ("classification", LogisticRegression(max_iter=1500, random_state=42))
    ])
    model.fit(x_train, y_train)
    proba = model.predict_proba(x_test)[:, 1]
    predicted = (proba >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, predicted, labels=[0, 1]).ravel()
    report = {
        "model": "logistic_regression_baseline",
        "train_rows": int(len(x_train)), "test_rows": int(len(x_test)),
        "train_prevalence": round(float(y_train.mean()), 4),
        "test_prevalence": round(float(y_test.mean()), 4),
        "roc_auc": round(float(roc_auc_score(y_test, proba)), 4),
        "average_precision": round(float(average_precision_score(y_test, proba)), 4),
        "brier_score": round(float(brier_score_loss(y_test, proba)), 4),
        "confusion_at_0_5": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "evaluation_note": "One-vintage random split; cannot establish out-of-time performance, causal effects or fairness",
        "excluded_features": ["sex_code", "education_code", "marriage_code", "age_years", "client_id"]
    }
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "model_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    # Numeric calibration-by-decile diagnostic. Not a deployment threshold.
    diag = pd.DataFrame({"observed": y_test.to_numpy(), "probability": proba})
    diag["risk_decile"] = pd.qcut(diag["probability"], q=10, duplicates="drop")
    calibration = (diag.groupby("risk_decile", observed=True)
                   .agg(customers=("observed", "count"), observed_default_rate=("observed", "mean"),
                        average_predicted_probability=("probability", "mean"))
                   .reset_index())
    calibration["risk_decile"] = calibration["risk_decile"].astype(str)
    calibration.to_csv(out / "model_calibration_by_decile.csv", index=False)
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/processed/credit_clients_clean.csv")
    ap.add_argument("--output", default="outputs/model")
    args = ap.parse_args()
    r = train_and_evaluate(args.input, args.output)
    print(json.dumps(r, indent=2))

if __name__ == "__main__":
    main()
