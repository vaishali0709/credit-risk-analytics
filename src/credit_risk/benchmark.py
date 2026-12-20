"""Check against known counts from the public UCI dataset, not model quality."""
import argparse
import json
from pathlib import Path
import pandas as pd
from .data import load_source, quality_checks, enrich
from .analytics import grouped_default_rate


def benchmark(path: str | Path) -> dict:
    raw = load_source(path)
    q = quality_checks(raw)
    enriched = enrich(raw)
    pay0 = grouped_default_rate(enriched, "pay_0").set_index("pay_0")
    limit = grouped_default_rate(enriched, "limit_group").set_index("limit_group")
    # These reference figures were independently reviewed in the notebook.
    # Do not treat a 30k-row synthetic sample as the original source.
    expected_status = {
        -2: (2759, 365), -1: (5686, 954), 0: (14737, 1888),
        1: (3688, 1252), 2: (2667, 1844), 3: (322, 244),
        4: (76, 52), 5: (26, 13), 6: (11, 6),
        7: (9, 7), 8: (19, 11)
    }
    expected_limits = {
        "Up to 50K": (7676, 2440),
        "50K-100K": (4822, 1244),
        "100K-200K": (7880, 1535),
        "Above 200K": (9622, 1417)
    }
    checks = {
        "rows_30000": q.rows == 30000,
        "cols_25": q.columns == 25,
        "defaults_6636": int(raw["default_next_month"].sum()) == 6636,
        "unique_ids": q.duplicate_ids == 0,
        "missing_0": q.missing_cells == 0,
        "undefined_education_345": q.undocumented_education == 345,
        "undefined_marriage_54": q.undocumented_marriage == 54,
        "pay0_zero_count_14737": int(pay0["customers"].get(0, 0)) == 14737,
        "pay0_two_defaults_1844": int(pay0["defaults"].get(2, 0)) == 1844,
        "limit_upto50k_count_7676": int(limit["customers"].get("Up to 50K", 0)) == 7676,
        "limit_above200k_default_1417": int(limit["defaults"].get("Above 200K", 0)) == 1417,
    }
    for status_code, (customers, defaults) in expected_status.items():
        checks[f"pay0_{status_code}_n"] = int(pay0["customers"].get(status_code, 0)) == customers
        checks[f"pay0_{status_code}_defaults"] = int(pay0["defaults"].get(status_code, 0)) == defaults
    for band, (customers, defaults) in expected_limits.items():
        checks[f"limit_{band}_n"] = int(limit["customers"].get(band, 0)) == customers
        checks[f"limit_{band}_defaults"] = int(limit["defaults"].get(band, 0)) == defaults
    checks["min_credit_limit_10000"] = int(raw["credit_limit_ntd"].min()) == 10000
    checks["max_credit_limit_1000000"] = int(raw["credit_limit_ntd"].max()) == 1000000
    return {"passed": all(checks.values()), "checks": checks}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", default="data/raw/credit_data.csv")
    a = p.parse_args()
    r = benchmark(a.input)
    print(json.dumps(r, indent=2))
    if not r["passed"]:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
