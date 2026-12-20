"""Run from repository root: python -m credit_risk.pipeline --input data/raw/credit_data.csv"""
from __future__ import annotations
import argparse
from pathlib import Path
from .data import load_source, quality_checks, require_pass, enrich, write_quality_json
from .analytics import write_analytics
from .report import make_brief


def run(input_file: str | Path, output_dir: str | Path = "outputs",
        processed_dir: str | Path = "data/processed") -> dict:
    out, processed = Path(output_dir), Path(processed_dir)
    out.mkdir(parents=True, exist_ok=True)
    processed.mkdir(parents=True, exist_ok=True)
    raw = load_source(input_file)
    report = quality_checks(raw)
    write_quality_json(report, out / "data_quality_report.json")
    require_pass(report)
    clean = enrich(raw)
    raw.to_csv(processed / "credit_clients_canonical.csv", index=False)
    clean.to_csv(processed / "credit_clients_clean.csv", index=False)
    metrics = write_analytics(clean, out)
    make_brief(out)
    print(f"OK: {metrics['customers']:,} customers; {metrics['defaults']:,} defaults; "
          f"default rate {metrics['default_rate_pct']:.2f}%")
    print(f"Saved metrics, risk brief and AI-grounding prompt to {out}")
    if report.warnings:
        print("Review data quality warnings:")
        for warning in report.warnings:
            print(f"  - {warning}")
    return metrics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="UCI CSV file, or XLS with xlrd extra")
    parser.add_argument("--output", default="outputs")
    parser.add_argument("--processed", default="data/processed")
    args = parser.parse_args()
    run(args.input, args.output, args.processed)


if __name__ == "__main__":
    main()
