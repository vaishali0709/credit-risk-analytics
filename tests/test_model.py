from credit_risk.pipeline import run
from credit_risk.model import train_and_evaluate


def test_model_uses_safely_excluded_demographics(tmp_path):
    outputs, processed = tmp_path / "outputs", tmp_path / "processed"
    run("data/sample/synthetic_example.csv", outputs, processed)
    result = train_and_evaluate(processed / "credit_clients_clean.csv", outputs / "model")
    assert 0 <= result["roc_auc"] <= 1
    assert "sex_code" in result["excluded_features"]
    assert (outputs / "model" / "model_metrics.json").exists()
