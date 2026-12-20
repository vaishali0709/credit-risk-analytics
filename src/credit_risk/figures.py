"""Generate publication-ready, evidence-backed static plots."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def make_figures(output_dir: str | Path):
    out = Path(output_dir)
    for file, title, x, filename in [
        ("default_by_repayment_status.csv", "Default rate by September repayment status", "pay_0", "repayment_status.png"),
        ("default_by_credit_limit.csv", "Default rate by credit limit (NT$)", "limit_group", "credit_limit_groups.png")
    ]:
        data = pd.read_csv(out / file)
        fig, ax = plt.subplots(figsize=(9, 4.4))
        labels = [str(v) for v in data[x]]
        bars = ax.bar(labels, data["default_rate_pct"])
        ax.set_title(title)
        ax.set_ylabel("Historical default rate (%)")
        ax.set_ylim(0, max(data["default_rate_pct"].max() * 1.25, 1))
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        for bar, count in zip(bars, data["customers"]):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                    f"n={count:,.0f}", ha="center", va="bottom", fontsize=7)
        fig.tight_layout()
        fig.savefig(out / filename, dpi=170, bbox_inches="tight")
        plt.close(fig)


if __name__ == "__main__":
    make_figures("outputs")
