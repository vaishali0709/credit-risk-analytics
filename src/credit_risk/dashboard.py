"""Run with python -m streamlit run src/credit_risk/dashboard.py."""
import csv
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "docs" / "evidence"
VIEWS = (
    ("Repayment", "repayment_status", "pay_0", "September repayment status", "Code",
     "Codes are shown as recorded. A code of 2 indicates a two-month delay."),
    ("Credit limits", "credit_limit", "limit_group", "Assigned credit limit", "Limit (NT$)",
     "Each band includes its upper boundary. Credit limit is the approved amount, not the bill balance."),
    ("Risk frequency", "delay_frequency", "n_months_2plus_delay", "Repeated payment delays", "Months",
     "Number of months from April to September with a repayment status of 2 or more. The months need not be consecutive."),
)


def load_data(folder):
    """Use a single run for all views and check each breakdown against the totals."""
    m = json.loads((folder / "portfolio_metrics.json").read_text(encoding="utf8"))
    if not 0 <= m["defaults"] <= m["customers"] or m["customers"] == 0:
        raise ValueError("Invalid portfolio totals")
    if round(100 * m["defaults"] / m["customers"], 2) != m["default_rate_pct"]:
        raise ValueError("Portfolio rate does not match the totals")
    tables = {}
    for _, name, key, *_ in VIEWS:
        with (folder / f"default_by_{name}.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = [(r[key], int(r["customers"]), int(r["defaults"])) for r in csv.DictReader(f)]
        if (len({r[0] for r in rows}) != len(rows) or
                any(n < 1 or not 0 <= d <= n for _, n, d in rows) or
                sum(n for _, n, _ in rows) != m["customers"] or
                sum(d for _, _, d in rows) != m["defaults"]):
            raise ValueError(f"Check counts in {name}")
        tables[name] = rows
    return m, tables


CSS = """
<style>
.cr{font-family:system-ui,sans-serif;color:#142d46;background:#fff;line-height:1.45;
font-variant-numeric:tabular-nums;border:1px solid #dbe4eb;border-radius:14px;
overflow:hidden;container-type:inline-size;font-size:15px}
.cr *{box-sizing:border-box}
.cr .mast{background:#102c46;color:white;padding:20px 26px}
.cr .eyebrow{font-size:11px;letter-spacing:1.6px;font-weight:700;color:#8ae2d3}
.cr .heading{font-weight:700;letter-spacing:-.8px;font-size:clamp(24px,3.5cqw,34px);margin:5px 0}
.cr .sub{font-size:14px;color:#d5e2ef}
.cr .metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;padding:19px 24px}
.cr .metric{font-size:13px;color:#486077}
.cr .value{font-weight:700;color:#142d46;font-size:clamp(21px,2.7cqw,31px);white-space:nowrap}
.cr .green{color:#00776e}
.cr .chart{padding:20px 24px}
.cr .title{font-size:21px;font-weight:700;letter-spacing:-.4px}
.cr .note{color:#50667b;font-size:14px;margin:4px 0 10px}
.cr .focus{background:#e6f6f3;border-left:4px solid #00776e;padding:12px 15px;
border-radius:4px;margin:14px 0;color:#143f40;overflow-wrap:anywhere}
.cr .row{display:grid;grid-template-columns:1.15fr 1fr .95fr 4fr .9fr;align-items:center;
border-bottom:1px solid #e8edf3;gap:12px;padding:8px 0;font-size:14px;text-align:right}
.cr .row>span:first-child{text-align:left;font-weight:600}
.cr .labels{color:#50667b;font-size:12px}
.cr .track{height:12px;background:#edf2f6;position:relative;border-radius:3px}
.cr .fill{display:block;height:100%;background:#537fa8;border-radius:3px}
.cr .above{background:#008379}
.cr .small{background:#9caebc}
.cr .guide{position:absolute;width:2px;top:-4px;bottom:-4px;background:#142d46}
.cr .rate{font-weight:700}
.cr .key{font-size:13px;color:#455c70;margin-top:13px}
@container(max-width:740px){
.cr .metrics{grid-template-columns:repeat(2,1fr);padding:14px}
.cr .chart,.cr .mast{padding:14px}
.cr .row{grid-template-columns:1.1fr 1fr 1fr 2fr 1fr;font-size:13px;gap:6px}
.cr .labels{font-size:11px}}
@container(max-width:510px){
.cr .row{grid-template-columns:1.1fr 1fr .94fr .95fr;gap:4px;font-size:12px}
.cr .row .track{grid-column:1/-1;grid-row:2;height:8px;margin:5px 0}
.cr .labels span:nth-child(4){display:none}
.cr .labels{font-size:10px}
.cr .value{font-size:18px}.cr .metric{font-size:11px}
.cr .title{font-size:18px}}
@media print{.cr{print-color-adjust:exact;break-inside:avoid}.cr .row{padding:4px 0}}
</style>
"""


def header(m):
    metrics = [
        ("Customers", f"{m['customers']:,}"), ("October defaults", f"{m['defaults']:,}"),
        ("Default rate", f"{m['default_rate_pct']:.2f}%"),
        ("Average limit", f"NT${m['average_credit_limit_ntd']:,.0f}"),
    ]
    items = "".join(f'<div class="metric">{label}<div class="value {color}">{value}</div></div>'
                    for (label, value), color in zip(metrics, ["", "", "green", ""]))
    return f"""<section class="cr"><div class="mast">
    <div class="eyebrow">PORTFOLIO REVIEW &nbsp; / &nbsp; TAIWAN &nbsp; · &nbsp; 2005</div>
    <div class="heading" role="heading" aria-level="1">Credit card default risk</div>
    <div class="sub">April–September repayment history · October outcomes · New Taiwan dollars</div>
    </div><div class="metrics">{items}</div></section>"""


def finding(name, rows, m):
    groups = {k: (n, d) for k, n, d in rows}

    def rate(k):
        n, d = groups[k]
        return f"{100*d/n:.2f}%"

    if name == "repayment_status" and "2" in groups and m["defaults"]:
        n, d = groups["2"]
        return (f"Code 2 accounted for <b>{100*d/m['defaults']:.2f}% of defaults</b> "
                f"and {100*n/m['customers']:.2f}% of customers. "
                f"Of {n:,} customers in this group, {d:,} defaulted.")
    if name == "credit_limit" and {"Up to 50K", "Above 200K"} <= groups.keys():
        return (f"The default rate was <b>{rate('Up to 50K')}</b> for limits up to NT$50,000 "
                f"and <b>{rate('Above 200K')}</b> above NT$200,000. "
                "This comparison cannot tell us what would happen if a limit changed.")
    if name == "delay_frequency" and {"0", "6"} <= groups.keys():
        return (f"The default rate was <b>{rate('6')}</b> for customers with a delay of at least "
                f"two months in every observation, versus <b>{rate('0')}</b> for those with none.")
    return "Compare the default rates alongside the number of customers in each group."


def chart(view, rows, m, ranked=False):
    _, name, _, title, label, note = view
    baseline = 100 * m["defaults"] / m["customers"]
    body = []
    if ranked:
        rows = sorted(rows, key=lambda r: r[2] / r[1], reverse=True)
    for k, n, d in rows:
        pct = 100 * d / n
        color = "small" if n < 100 else ("above" if pct > baseline else "")
        body.append(f"""<div class="row"><span>{escape(k)}{' *' if n < 100 else ''}</span>
        <span>{n:,}</span><span>{d:,}</span>
        <span class="track" aria-hidden="true"><span class="fill {color}" style="width:{pct:.4f}%"></span>
        <span class="guide" style="left:{baseline:.4f}%"></span></span>
        <span class="rate">{pct:.2f}%</span></div>""")
    caution = " &nbsp; * Fewer than 100 customers. Interpret with care." if any(n < 100 for _, n, _ in rows) else ""
    return f"""<section class="cr"><div class="chart"><div class="title" role="heading" aria-level="2">{title}</div>
    <div class="note">{note}</div><div class="focus">{finding(name, rows, m)}</div>
    <div class="row labels"><span>{label}</span><span>Customers</span><span>Defaults</span>
    <span>Share who defaulted · 0–100%</span><span>Rate</span></div>
    {''.join(body)}<div class="key">Vertical marker = portfolio default rate ({baseline:.2f}%).{caution}</div>
    </div></section>"""


def main():
    import streamlit as st
    st.set_page_config(page_title="Credit card default risk", layout="wide")
    outputs = ROOT / "outputs"
    folder = outputs if (outputs / "portfolio_metrics.json").is_file() else REFERENCE
    try:
        m, tables = load_data(folder)
    except (ValueError, OSError, KeyError, TypeError, csv.Error) as error:
        st.error(f"Could not reconcile the dashboard data. Run the pipeline again. {error}")
        st.stop()
        return

    st.html(CSS + header(m))
    st.caption("Showing the published UCI sample." if folder == REFERENCE else "Showing the latest local pipeline results.")
    ranked = st.checkbox("Sort groups by highest default rate", value=False)
    tabs = st.tabs([v[0] for v in VIEWS])
    for tab, view in zip(tabs, VIEWS):
        name = view[1]
        with tab:
            st.html(CSS + chart(view, tables[name], m, ranked))
            source = folder / f"default_by_{name}.csv"
            st.download_button("Download group data", source.read_bytes(), file_name=source.name,
                               mime="text/csv", key=name)
    with st.expander("How to read the results"):
        st.write("Each rate is the number of October defaults divided by the number of customers in that group. "
                 "Each customer appears once per tab. The four figures at the top cover the full portfolio.")
        st.write("The three views cover the same customers. Adding their totals together would count people three times. "
                 "The history covers one period and cannot establish future performance.")
    pdf = ROOT / "docs" / "Credit_Risk_Overview.pdf"
    if pdf.exists():
        st.download_button("Download the original UCI overview · PDF", pdf.read_bytes(),
                           file_name=pdf.name, mime="application/pdf")
    st.caption("Source · I-Cheng Yeh (2009), [UCI Default of Credit Card Clients](https://doi.org/10.24432/C55S3H) · CC BY 4.0")


if __name__ == "__main__":
    main()
