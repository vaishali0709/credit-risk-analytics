"""One-command, evidence-producing validation for UCI credit-default portfolio project.

The verification report distinguishes completed checks from checks that could not be run.
A successful synthetic smoke test is never represented as verification on real data.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path

from .pipeline import run
from .benchmark import benchmark
from .model import train_and_evaluate


TABLE_COUNTS = {
    "raw_credit_clients": 1,
    "customers": 1,
    "default_outcomes": 1,
    "repayment_status": 6,
    "bill_statements": 6,
    "payments": 6,
}


def sql_statements(file_path: str | Path) -> list[str]:
    """Parse the project's simple SQL scripts (no stored procedures/embedded semicolons)."""
    lines = []
    for line in Path(file_path).read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("--") or not line.strip():
            continue
        lines.append(line)
    return [piece.strip() for piece in "\n".join(lines).split(";") if piece.strip()]


def mysql_configuration():
    """Return connection args, asking for a password only for explicit MySQL runs."""
    from getpass import getpass
    password = os.getenv("MYSQL_PASSWORD")
    if password is None:
        password = getpass("Local MySQL password (not saved): ")
    return dict(host=os.getenv("MYSQL_HOST", "127.0.0.1"),
                port=int(os.getenv("MYSQL_PORT", "3306")),
                user=os.getenv("MYSQL_USER", "root"),
                password=password, charset="utf8mb4")


def verify_mysql(canonical_csv: Path, python_metrics: dict, root: Path,
                 *, replace: bool = False) -> dict:
    """Execute schema+views, import all tables and compare independent SQL aggregates.

    Requires a reachable MySQL 8 server; does not mock or emulate it.
    """
    import pymysql
    from .mysql_loader import load_mysql
    cfg = mysql_configuration()
    cn = pymysql.connect(**cfg, autocommit=True)
    try:
        with cn.cursor() as cur:
            cur.execute("SELECT VERSION()")
            version = str(cur.fetchone()[0])
            # MariaDB may work for some SQL, but it is not MySQL 8 evidence.
            if "MariaDB" in version or int(version.split(".", 1)[0]) < 8:
                raise RuntimeError(f"Actual MySQL 8+ required for certification; detected: {version}")
            for script in ("01_schema.sql", "02_analytical_views.sql"):
                for statement in sql_statements(root / "sql" / script):
                    cur.execute(statement)
    finally:
        cn.close()
    # Keep the password only in this process; it is never written to a file.
    previous = os.environ.get("MYSQL_PASSWORD")
    os.environ["MYSQL_PASSWORD"] = cfg["password"]
    try:
        load_mysql(canonical_csv, replace=replace)
    finally:
        if previous is None:
            os.environ.pop("MYSQL_PASSWORD", None)
        else:
            os.environ["MYSQL_PASSWORD"] = previous
    cn = pymysql.connect(**cfg, database="credit_risk_analytics")
    n = int(python_metrics["customers"])
    checks = {}
    try:
        with cn.cursor() as cur:
            for table, multiplier in TABLE_COUNTS.items():
                cur.execute(f"SELECT COUNT(*) FROM `{table}`")
                actual = int(cur.fetchone()[0])
                expected = n * multiplier
                checks[f"{table}_row_count"] = dict(ok=actual == expected, actual=actual, expected=expected)
            cur.execute("SELECT customers, defaults, default_rate_pct FROM v_portfolio_kpis")
            result = cur.fetchone()
            if result is None:
                raise RuntimeError("v_portfolio_kpis returned no result")
            sql_customers, sql_defaults, sql_rate = result
            for name, actual, expected in (
                ("portfolio_customers", int(sql_customers), n),
                ("portfolio_defaults", int(sql_defaults), int(python_metrics["defaults"])),
                ("portfolio_default_rate_pct", float(sql_rate), float(python_metrics["default_rate_pct"]))):
                checks[name] = dict(ok=actual == expected, actual=actual, expected=expected)
            # Verify segment-level outputs, not just the overall KPI.
            import pandas as pd
            raw_df = pd.read_csv(canonical_csv)
            expected_status = (raw_df.groupby("pay_0")["default_next_month"]
                               .agg(["count", "sum"]).sort_index())
            cur.execute("SELECT status_code, customers, defaults FROM v_default_by_september_status")
            mysql_status = {int(s): (int(n_rows), int(defaults)) for s, n_rows, defaults in cur.fetchall()}
            py_status = {int(code): (int(row["count"]), int(row["sum"]))
                         for code, row in expected_status.iterrows()}
            checks["september_status_sql_python_match"] = {
                "ok": mysql_status == py_status, "actual": mysql_status, "expected": py_status}
            bands = pd.cut(raw_df["credit_limit_ntd"],
                           bins=[0, 50000, 100000, 200000, float("inf")],
                           labels=["Up to 50K", "50K-100K", "100K-200K", "Above 200K"],
                           include_lowest=True)
            py_band_rows = (raw_df.assign(limit_band=bands).groupby("limit_band", observed=True)
                            ["default_next_month"].agg(["count", "sum"]))
            expected_bands = {str(k): (int(v["count"]), int(v["sum"]))
                              for k, v in py_band_rows.iterrows()}
            cur.execute("SELECT limit_band, customers, defaults FROM v_default_by_limit_band")
            sql_bands = {str(b): (int(c), int(d)) for b, c, d in cur.fetchall()}
            checks["credit_limit_band_sql_python_match"] = {
                "ok": sql_bands == expected_bands, "actual": sql_bands, "expected": expected_bands}
            # Count data at each monthly slot. A total 6n count is not enough to
            # guarantee that every client received exactly one record per month.
            for table in ("repayment_status", "bill_statements", "payments"):
                cur.execute(f"SELECT month_slot, COUNT(*) FROM `{table}` GROUP BY month_slot ORDER BY month_slot")
                observed = dict((int(k), int(v)) for k, v in cur.fetchall())
                checks[f"{table}_slots"] = dict(ok=observed == {j: n for j in range(1, 7)},
                                                   actual=observed, expected={j: n for j in range(1, 7)})
            # Check actual row-level fidelity between raw and normalized tables.
            for table, raw_expr, normalized_expr in (
                ("customers", "r.credit_limit_ntd", "c.credit_limit_ntd"),
                ("default_outcomes", "r.default_next_month", "d.default_next_month"),
            ):
                alias = "c" if table == "customers" else "d"
                cur.execute(f"SELECT COUNT(*) FROM raw_credit_clients r LEFT JOIN `{table}` {alias} "
                            f"ON r.client_id={alias}.client_id "
                            f"WHERE {normalized_expr} IS NULL OR {raw_expr} <> {normalized_expr}")
                mismatches = int(cur.fetchone()[0])
                checks[f"{table}_raw_value_mismatches"] = dict(ok=mismatches == 0, actual=mismatches, expected=0)
            # Verify no monthly value was shifted to the wrong customer / month.
            for table, value_col, raw_prefix, slot_names in (
                ("repayment_status", "status_code", "pay", ("pay_0", "pay_2", "pay_3", "pay_4", "pay_5", "pay_6")),
                ("bill_statements", "bill_amount_ntd", "bill", tuple(f"bill_amt{i}" for i in range(1, 7))),
                ("payments", "previous_payment_ntd", "payment", tuple(f"pay_amt{i}" for i in range(1, 7))),
            ):
                expression = "CASE x.month_slot " + " ".join(
                    f"WHEN {i} THEN r.`{c}`" for i, c in enumerate(slot_names, 1)) + " END"
                cur.execute(f"SELECT COUNT(*) FROM `{table}` x JOIN raw_credit_clients r USING(client_id) "
                            f"WHERE x.`{value_col}` <> ({expression})")
                mismatches = int(cur.fetchone()[0])
                checks[f"{table}_monthly_value_mismatches"] = dict(ok=mismatches == 0, actual=mismatches, expected=0)
    finally:
        cn.close()
    passed = all(c["ok"] for c in checks.values())
    return {"passed": passed, "database_engine": version, "checks": checks}


def run_verification(input_file: str | Path, *, mysql: bool = False,
                     replace: bool = False, root: str | Path | None = None) -> dict:
    root = Path(root) if root else Path.cwd()
    input_file = Path(input_file).resolve()
    output_dir = root / "outputs"
    processed_dir = root / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)
    result = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": input_file.name,
        "real_uci_benchmark": {"status": "not_run"},
        "python_pipeline": {"status": "not_run"},
        "model": {"status": "not_run"},
        "mysql_8_integration": {"status": "not_run"},
        "fully_verified": False,
    }
    try:
        bench = benchmark(input_file)
        result["real_uci_benchmark"] = {"status": "pass" if bench["passed"] else "fail", **bench}
        if not bench["passed"]:
            raise ValueError("UCI reference benchmark did not pass; inspect source and do not certify")
        metrics = run(input_file, output_dir, processed_dir)
        result["python_pipeline"] = {"status": "pass", "metrics": metrics}
        model = train_and_evaluate(processed_dir / "credit_clients_clean.csv", output_dir / "model")
        result["model"] = {"status": "pass", "metrics": model}
        if mysql:
            result["mysql_8_integration"] = {"status": "attempted"}
            try:
                db = verify_mysql(processed_dir / "credit_clients_canonical.csv", metrics, root, replace=replace)
                result["mysql_8_integration"] = {"status": "pass" if db["passed"] else "fail", **db}
            except Exception as db_error:
                result["mysql_8_integration"] = {"status": "fail", "error": f"{type(db_error).__name__}: {db_error}"}
                raise
        result["fully_verified"] = all(result[k]["status"] == "pass" for k in
            ("real_uci_benchmark", "python_pipeline", "model", "mysql_8_integration"))
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["fully_verified"] = False
    finally:
        (output_dir / "verification_report.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main():
    ap = argparse.ArgumentParser(description="Verify UCI data, Python pipeline, baseline model, and optionally real MySQL 8")
    ap.add_argument("--input", default="data/raw/credit_data.csv")
    ap.add_argument("--mysql", action="store_true", help="Test against a real local MySQL 8+ server")
    ap.add_argument("--replace", action="store_true", help="Explicitly replace existing rows only in project database")
    args = ap.parse_args()
    result = run_verification(args.input, mysql=args.mysql, replace=args.replace)
    print(json.dumps({k: (v.get("status") if isinstance(v, dict) else v) for k, v in result.items()
                      if k in ("real_uci_benchmark", "python_pipeline", "model", "mysql_8_integration", "fully_verified", "error")}, indent=2))
    print("Detailed evidence: outputs/verification_report.json")
    if args.mysql:
        success = result["fully_verified"]
    else:
        # Python-only is a valid partial verification run and should exit 0
        # when its requested stages pass. Never claim fully_verified=True.
        success = all(result[stage]["status"] == "pass" for stage in
                      ("real_uci_benchmark", "python_pipeline", "model"))
    if not success:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
