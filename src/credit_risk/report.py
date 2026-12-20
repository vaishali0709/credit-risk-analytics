"""Deterministic management brief and AI-grounding handoff."""
from pathlib import Path
import json
import pandas as pd


def make_brief(output_dir: Path) -> None:
    m = json.loads((output_dir / "portfolio_metrics.json").read_text(encoding="utf-8"))
    risk = pd.read_csv(output_dir / "default_by_repayment_status.csv")
    limits = pd.read_csv(output_dir / "default_by_credit_limit.csv")
    def find(tbl, key, value):
        row = tbl.loc[tbl[key] == value]
        return None if row.empty else row.iloc[0]
    a, b = find(risk, "pay_0", 0), find(risk, "pay_0", 2)
    low, high = find(limits, "limit_group", "Up to 50K"), find(limits, "limit_group", "Above 200K")
    lines = ["# Credit Risk — Portfolio Brief", "", "## Scope and provenance",
             f"Historical UCI Taiwan credit-card clients, {m['dataset_period']}. All amounts NTD.",
             "The source covers individual cardholders and contains no verified fraud or AML labels.", "",
             "## Portfolio KPIs", f"- Customers: **{m['customers']:,}**",
             f"- Recorded next-month defaults: **{m['defaults']:,}**",
             f"- Historical default rate: **{m['default_rate_pct']:.2f}%**", "", "## Observations"]
    if a is not None and b is not None:
        lines += [f"- PAY_0=0: {a['customers']:,.0f} customers; default rate **{a['default_rate_pct']:.2f}%**.",
                  f"- PAY_0=2: {b['customers']:,.0f} customers; default rate **{b['default_rate_pct']:.2f}%**."]
    if low is not None and high is not None:
        lines += [f"- Limits up to NT$50,000: observed default rate **{low['default_rate_pct']:.2f}%**.",
                  f"- Limits above NT$200,000: observed default rate **{high['default_rate_pct']:.2f}%**."]
    lines += ["", "## Recommended next analysis",
              "1. Test whether repayment-history associations persist after accounting for credit limit.",
              "2. Review segment sample sizes and confidence intervals before changing monitoring thresholds.",
              "3. Confirm data definitions and historical applicability with the risk/compliance team.", "",
              "## Cautions", "Associations are not causal; individual credit approval or denial is out of scope.",
              "No real compliance report is produced by this dataset, and fraud/AML data are absent."]
    (output_dir / "executive_brief.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    prompt = ["# Grounded AI drafting prompt — no API or charges required", "",
              "You are helping a human credit-risk analyst draft an executive briefing.",
              "Use ONLY the verified aggregate facts below, never invent merchant/fraud/AML outcomes,",
              "new calculations, causes, or lending recommendations. If information is absent, say so.",
              "Add an explicit disclaimer about historical Taiwan consumer data and human review.",
              "Keep all numeric claims traceable to these artifacts.", "", "## Verified aggregate metrics",
              "```json", json.dumps(m, indent=2), "```", "", "## SQL/Python output summaries",
              "### Repayment status (sample size matters)", risk.to_csv(index=False),
              "### Credit limit", limits.to_csv(index=False),
              "", "Task: Provide 3 findings, 3 limitations, and 3 follow-up validation questions."]
    (output_dir / "ai_assisted_reporting_prompt.md").write_text("\n".join(prompt), encoding="utf-8")
