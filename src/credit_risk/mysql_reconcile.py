"""Compare independently generated Python and MySQL portfolio metrics."""
import argparse
import json
import os
from getpass import getpass
from pathlib import Path
import pymysql


def check(metrics_path: str | Path):
    expected = json.loads(Path(metrics_path).read_text(encoding="utf-8"))
    pwd = os.getenv("MYSQL_PASSWORD")
    if pwd is None:
        pwd = getpass("MySQL password: ")
    cn = pymysql.connect(host=os.getenv("MYSQL_HOST", "localhost"),
                         user=os.getenv("MYSQL_USER", "root"), password=pwd,
                         port=int(os.getenv("MYSQL_PORT", "3306")),
                         database="credit_risk_analytics")
    try:
        with cn.cursor() as cur:
            cur.execute("SELECT customers, defaults, default_rate_pct FROM v_portfolio_kpis")
            sql_n, sql_defaults, sql_rate = cur.fetchone()
        comparisons = {
            "customers": (int(sql_n), int(expected["customers"])),
            "defaults": (int(sql_defaults), int(expected["defaults"])),
            "default_rate_pct": (float(sql_rate), float(expected["default_rate_pct"]))
        }
        for k, (sql_value, python_value) in comparisons.items():
            print(f"{k}: MySQL={sql_value} | Python={python_value}")
        if any(a != b for a, b in comparisons.values()):
            raise ValueError("Reconciliation failed: Python and MySQL metrics do not match")
        print("PASS: Python/MySQL KPI reconciliation")
    finally:
        cn.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--metrics", default="outputs/portfolio_metrics.json")
    check(p.parse_args().metrics)

if __name__ == "__main__":
    main()
