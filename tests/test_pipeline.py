from pathlib import Path
import json
import numpy as np
import pandas as pd
import pytest
from credit_risk.data import (RAW_COLS, normalize, load_source, quality_checks,
                              require_pass, enrich)
from credit_risk.analytics import grouped_default_rate
from credit_risk.pipeline import run
from credit_risk.report import make_brief


def test_source_sample_valid():
    raw = load_source("data/sample/synthetic_example.csv")
    assert len(raw) == 120
    assert len(raw.columns) == 25
    quality = quality_checks(raw)
    require_pass(quality)
    clean = enrich(raw)
    assert "education_group" in clean.columns
    assert clean.loc[clean["education_code"] == 0, "education_group"].eq("Unknown").all()
    by = grouped_default_rate(clean, "pay_0")
    assert by["customers"].sum() == 120
    assert by["defaults"].sum() == int(raw["default_next_month"].sum())


def test_duplicate_ids_are_blocking():
    raw = load_source("data/sample/synthetic_example.csv")
    raw.loc[1, "client_id"] = raw.loc[0, "client_id"]
    with pytest.raises(ValueError, match="duplicate_ids"):
        require_pass(quality_checks(raw))


def test_undocumented_categories_preserved():
    raw = load_source("data/sample/synthetic_example.csv")
    raw.loc[0, "education_code"] = 6
    raw.loc[1, "marriage_code"] = 0
    after = enrich(raw)
    assert after.loc[0, "education_code"] == 6
    assert after.loc[0, "education_group"] == "Unknown"
    assert after.loc[1, "marriage_group"] == "Unknown"


def test_no_silent_drop_from_bad_value():
    raw = load_source("data/sample/synthetic_example.csv")
    raw.loc[0, "credit_limit_ntd"] = -1
    with pytest.raises(ValueError, match="nonpositive_limits"):
        require_pass(quality_checks(raw))


def test_two_header_rows_are_supported(tmp_path):
    raw = load_source("data/sample/synthetic_example.csv")
    file = tmp_path / "two_header.csv"
    with file.open("w", encoding="utf-8") as stream:
        stream.write(",".join(f"X{i}" for i in range(25)) + "\n")
        raw.to_csv(stream, index=False)
    loaded = load_source(file)
    assert len(loaded) == 120


def test_full_offline_smoke(tmp_path):
    out, processed = tmp_path / "outputs", tmp_path / "processed"
    metrics = run("data/sample/synthetic_example.csv", out, processed)
    assert metrics["customers"] == 120
    assert (out / "portfolio_metrics.json").exists()
    assert (out / "executive_brief.md").exists()
    assert (out / "ai_assisted_reporting_prompt.md").exists()
    assert len(pd.read_csv(processed / "credit_clients_clean.csv")) == 120
