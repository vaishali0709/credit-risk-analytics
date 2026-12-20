"""Transactional 5-table MySQL loader with explicit safety gate for replacing data."""
from __future__ import annotations
import argparse
import os
from datetime import date
from pathlib import Path
import pandas as pd
import pymysql
from .data import RAW_COLS, PAY_STATUS_COLS, BILL_COLS, PAYMENT_COLS, quality_checks, require_pass

MONTHS = {1:date(2005,9,1), 2:date(2005,8,1), 3:date(2005,7,1),
          4:date(2005,6,1), 5:date(2005,5,1), 6:date(2005,4,1)}


def load_mysql(csv: str | Path, *, replace: bool = False, chunk_size: int = 800):
    raw = pd.read_csv(csv)
    if list(raw.columns) != RAW_COLS:
        raise ValueError("Use the canonical CSV from pipeline: data/processed/credit_clients_canonical.csv")
    require_pass(quality_checks(raw))
    # Credentials are never stored in this repo; see .env.example.
    host = os.getenv("MYSQL_HOST", "localhost")
    user = os.getenv("MYSQL_USER", "root")
    passwd = os.getenv("MYSQL_PASSWORD")
    if passwd is None:
        from getpass import getpass
        passwd = getpass("MySQL password: ")
    conn = pymysql.connect(host=host, user=user, password=passwd,
                           database="credit_risk_analytics", port=int(os.getenv("MYSQL_PORT", "3306")),
                           autocommit=False, charset="utf8mb4")
    tables = ["raw_credit_clients", "customers", "repayment_status",
              "bill_statements", "payments", "default_outcomes"]
    # A guard prevents surprises on already populated local databases.
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM raw_credit_clients")
            old_count = cur.fetchone()[0]
            if old_count and not replace:
                raise RuntimeError("Existing data found. Default is safe/no-overwrite. "
                                   "To explicitly replace this project DB use --replace.")
            if old_count:
                for tbl in reversed(tables):
                    cur.execute(f"DELETE FROM `{tbl}`")
            q = lambda n: ",".join(["%s"] * n)
            raw_cols_sql = ",".join(f"`{col}`" for col in RAW_COLS)
            batch = []
            for row in raw.itertuples(index=False, name=None):
                batch.append(tuple(int(v) for v in row))
                if len(batch) >= chunk_size:
                    cur.executemany(f"INSERT INTO raw_credit_clients ({raw_cols_sql}) VALUES ({q(len(RAW_COLS))})", batch)
                    batch.clear()
            if batch:
                cur.executemany(f"INSERT INTO raw_credit_clients ({raw_cols_sql}) VALUES ({q(len(RAW_COLS))})", batch)
            batch = [(int(r.client_id), int(r.credit_limit_ntd), int(r.sex_code), int(r.education_code),
                      int(r.marriage_code), int(r.age_years)) for r in raw.itertuples(index=False)]
            cur.executemany(f"INSERT INTO customers VALUES ({q(6)})", batch)
            cur.executemany(f"INSERT INTO default_outcomes VALUES ({q(3)})",
                            [(int(r.client_id), date(2005,10,1), int(r.default_next_month))
                             for r in raw.itertuples(index=False)])
            # 6 months per customer; source names PAY_0, PAY_2..PAY_6 are NOT a typo.
            for table, cols in (("repayment_status", PAY_STATUS_COLS),
                                ("bill_statements", BILL_COLS), ("payments", PAYMENT_COLS)):
                sql = f"INSERT INTO `{table}` VALUES ({q(4)})"
                chunk = []
                for r in raw.itertuples(index=False):
                    for idx, col in enumerate(cols, start=1):
                        chunk.append((int(r.client_id), idx, MONTHS[idx], int(getattr(r, col))))
                        if len(chunk) >= chunk_size:
                            cur.executemany(sql, chunk)
                            chunk.clear()
                if chunk:
                    cur.executemany(sql, chunk)
            expected = len(raw)
            for name, want in (("raw_credit_clients", expected), ("customers", expected),
                               ("default_outcomes", expected), ("repayment_status", expected*6),
                               ("bill_statements", expected*6), ("payments", expected*6)):
                cur.execute(f"SELECT COUNT(*) FROM `{name}`")
                count = int(cur.fetchone()[0])
                if count != want:
                    raise RuntimeError(f"Mismatch in {name}: expected {want}, found {count}")
        conn.commit()
        print(f"MySQL load committed: {expected:,} clients; 6 observations per client in each monthly table")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/processed/credit_clients_canonical.csv")
    ap.add_argument("--replace", action="store_true", help="Explicitly replace existing rows in this project's 6 tables")
    args = ap.parse_args()
    load_mysql(args.input, replace=args.replace)

if __name__ == "__main__":
    main()
