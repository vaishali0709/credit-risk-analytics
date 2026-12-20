from pathlib import Path
from credit_risk.verify import sql_statements, run_verification


def test_sql_scripts_parse_without_empty_statements():
    root = Path(__file__).resolve().parents[1]
    schema = sql_statements(root / 'sql' / '01_schema.sql')
    views = sql_statements(root / 'sql' / '02_analytical_views.sql')
    assert len(schema) == 8, len(schema)  # CREATE DB, USE, six tables
    assert len(views) == 5, len(views)    # USE and four portfolio views
    assert all(s.strip() and not s.lstrip().startswith('--') for s in schema + views)


def test_sample_does_not_pretend_to_be_real_data(tmp_path):
    root = Path(__file__).resolve().parents[1]
    result = run_verification(root / 'data/sample/synthetic_example.csv', root=tmp_path)
    assert result['real_uci_benchmark']['status'] == 'fail'
    assert result['fully_verified'] is False
    assert result['mysql_8_integration']['status'] == 'not_run'
    assert (tmp_path / 'outputs/verification_report.json').exists()
