"""Source data reader, canonicalization, and non-destructive data checks."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import json
import pandas as pd

MONTH_SLOTS = (1, 2, 3, 4, 5, 6)
PAY_STATUS_COLS = ["pay_0", "pay_2", "pay_3", "pay_4", "pay_5", "pay_6"]
BILL_COLS = [f"bill_amt{i}" for i in MONTH_SLOTS]
PAYMENT_COLS = [f"pay_amt{i}" for i in MONTH_SLOTS]
RAW_COLS = [
    "client_id", "credit_limit_ntd", "sex_code", "education_code", "marriage_code", "age_years",
    *PAY_STATUS_COLS, *BILL_COLS, *PAYMENT_COLS, "default_next_month"
]
RENAMES = {
    "ID": "client_id", "LIMIT_BAL": "credit_limit_ntd", "SEX": "sex_code",
    "EDUCATION": "education_code", "MARRIAGE": "marriage_code", "AGE": "age_years",
    **{f"PAY_{n}": f"pay_{n}" for n in (0, 2, 3, 4, 5, 6)},
    **{f"BILL_AMT{i}": f"bill_amt{i}" for i in MONTH_SLOTS},
    **{f"PAY_AMT{i}": f"pay_amt{i}" for i in MONTH_SLOTS},
    "default payment next month": "default_next_month",
    "default.payment.next.month": "default_next_month", "Y": "default_next_month",
}
EDU = {1: "Graduate school", 2: "University", 3: "High school", 4: "Other documented"}
MARITAL = {1: "Married", 2: "Single", 3: "Other documented"}

@dataclass
class QualityResult:
    rows: int
    columns: int
    missing_cells: int
    duplicate_ids: int
    invalid_targets: int
    nonpositive_limits: int
    nonpositive_ages: int
    negative_payment_entries: int
    undocumented_education: int
    undocumented_marriage: int
    negative_bill_entries: int
    warnings: list[str]

    def to_dict(self):
        return asdict(self)


def load_source(path: str | Path) -> pd.DataFrame:
    """Read official two-header-row XLS or either one/two header-row CSV.

    A CSV created from Excel with a second header row is auto-detected. No
    data are silently skipped after the header is identified.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Input file not found: {path}")
    suffix = path.suffix.lower()
    if suffix == ".csv":
        frame = pd.read_csv(path, encoding="utf-8-sig")
        if "ID" not in frame.columns and "client_id" not in frame.columns:
            frame = pd.read_csv(path, encoding="utf-8-sig", header=1)
    elif suffix == ".xls":
        frame = pd.read_excel(path, sheet_name="Data", header=1, engine="xlrd")
    elif suffix == ".xlsx":
        frame = pd.read_excel(path, sheet_name="Data", header=1)
    else:
        raise ValueError("Supported formats: .csv, .xls, .xlsx")
    return normalize(frame)


def normalize(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    frame.columns = [str(x).strip() for x in frame.columns]
    frame = frame.rename(columns=RENAMES)
    missing = [name for name in RAW_COLS if name not in frame.columns]
    if missing:
        raise ValueError(f"Missing required source columns: {missing}. Found: {frame.columns.tolist()}")
    # Preserve exact source values; reject malformed records rather than impute silently.
    frame = frame[RAW_COLS].copy()
    for col in RAW_COLS:
        frame[col] = pd.to_numeric(frame[col], errors="raise")
    if frame.isna().any().any():
        raise ValueError("Source contains missing values: resolve upstream; no automatic dropping")
    for col in RAW_COLS:
        if not (frame[col] % 1 == 0).all():
            raise ValueError(f"Unexpected non-integer values in column {col}")
        frame[col] = frame[col].astype("int64")
    return frame


def quality_checks(df: pd.DataFrame) -> QualityResult:
    warnings = []
    n_edu = int((~df["education_code"].isin(EDU)).sum())
    n_marital = int((~df["marriage_code"].isin(MARITAL)).sum())
    n_payments = int((df[PAYMENT_COLS] < 0).sum().sum())
    n_bills = int((df[BILL_COLS] < 0).sum().sum())
    n_ages = int((df["age_years"] <= 0).sum())
    n_limits = int((df["credit_limit_ntd"] <= 0).sum())
    if n_edu:
        warnings.append(f"{n_edu} undocumented education codes: mapped to Unknown for reporting only")
    if n_marital:
        warnings.append(f"{n_marital} undocumented marital codes: mapped to Unknown for reporting only")
    if n_bills:
        warnings.append(f"{n_bills} negative bill amounts: preserved; may reflect credits or adjustments")
    if n_payments:
        warnings.append(f"{n_payments} negative payment entries: investigate before interpreting payments")
    if ((df["age_years"] < 18) | (df["age_years"] > 100)).any():
        warnings.append("Ages outside 18–100 were found; review before using in decisions")
    if (df[PAY_STATUS_COLS] < -2).any().any() or (df[PAY_STATUS_COLS] > 9).any().any():
        warnings.append("Repayment status outside -2..9 found; source does not fully define all codes")
    return QualityResult(
        rows=len(df), columns=len(df.columns), missing_cells=int(df.isna().sum().sum()),
        duplicate_ids=int(df["client_id"].duplicated().sum()),
        invalid_targets=int((~df["default_next_month"].isin([0, 1])).sum()),
        nonpositive_limits=n_limits, nonpositive_ages=n_ages,
        negative_payment_entries=n_payments, undocumented_education=n_edu,
        undocumented_marriage=n_marital, negative_bill_entries=n_bills, warnings=warnings
    )


def require_pass(report: QualityResult) -> None:
    failures = {k: getattr(report, k) for k in (
        "missing_cells", "duplicate_ids", "invalid_targets", "nonpositive_limits", "nonpositive_ages")
                if getattr(report, k) != 0}
    if failures:
        raise ValueError(f"Blocking data-quality failures: {failures}")


def enrich(df: pd.DataFrame) -> pd.DataFrame:
    """Add derived features without replacing any source values."""
    out = df.copy()
    out["education_group"] = out["education_code"].map(EDU).fillna("Unknown")
    out["marriage_group"] = out["marriage_code"].map(MARITAL).fillna("Unknown")
    out["limit_group"] = pd.cut(
        out["credit_limit_ntd"], bins=[0, 50_000, 100_000, 200_000, float("inf")],
        labels=["Up to 50K", "50K-100K", "100K-200K", "Above 200K"], include_lowest=True
    )
    # >= 2 is clearly defined as 2+ months past due in UCI codebook.
    out["delayed_2plus_sept"] = (out["pay_0"] >= 2).astype("int64")
    out["n_months_2plus_delay"] = (out[PAY_STATUS_COLS] >= 2).sum(axis=1).astype("int64")
    out["any_2plus_delay"] = (out["n_months_2plus_delay"] >= 1).astype("int64")
    return out


def write_quality_json(report: QualityResult, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
