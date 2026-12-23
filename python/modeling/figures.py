"""Draw the three model figures from the CSV files saved by train.py, and set the look of the README charts."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter

from config import ROOT

SOURCE = ROOT / "docs/model"
OUTPUT = ROOT / "docs/figures"
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
MODEL, RULE, RETRAINED = "#257de0", "#f47230", "#00b894"

plt.rcParams.update({
    "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "axes.edgecolor": GRID,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "lines.linewidth": 2,
    "svg.hashsalt": "bank"})


# The README charts share the Tableau dashboard's colours and font: orange for what the title is
# about, black for the comparison and grey for the rest.
ACCENT, BLACK, SOFT, GREY = "#c2410c", "#1c1c1c", "#5c5c5c", "#b9b9b9"
DASHBOARD = {"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
             "text.color": BLACK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT}


def finish(figure: plt.Figure, name: str) -> None:
    figure.tight_layout()
    figure.savefig(OUTPUT / f"{name}.png", dpi=160, metadata={"Software": None})
    plt.close(figure)


@plt.rc_context(DASHBOARD)
def gains() -> None:
    table = pd.read_csv(SOURCE / "tradeoff.csv")
    figure, axis = plt.subplots(figsize=(7, 4.6))
    for name, color, label in (
        ("simple_rule", ACCENT, "Suggested order"), ("logistic_customer", BLACK, "Predictive model")):
        rows = table[table["score"] == name]
        axis.plot([0, *rows["share_called"]], [0, *rows["recall"]], color=color, label=label)
    axis.plot([0, 1], [0, 1], color=SOFT, linestyle="--", linewidth=1.2, label="Random order")
    axis.set(xlabel="Share of each month's list called", ylabel="Share of subscribers found",
             xlim=(0, 1), ylim=(0, 1))
    axis.xaxis.set_major_formatter(PercentFormatter(1))
    axis.yaxis.set_major_formatter(PercentFormatter(1))
    axis.set_title("The suggested order finds slightly more subscribers than the model",
                   loc="left", fontsize=12, fontweight="bold")
    axis.legend(loc="lower right")
    finish(figure, "gains")


def calibration() -> None:
    table = pd.read_csv(SOURCE / "calibration.csv")
    figure, axis = plt.subplots(figsize=(6, 4.6))
    axis.plot([0, 0.6], [0, 0.6], color=MUTED, linestyle="--", linewidth=1.2,
              label="Perfect prediction")
    axis.plot(table["mean_predicted"], table["actual_rate"], color=MODEL, marker="o",
              markersize=8, markeredgecolor="white", markeredgewidth=1.5, label="Model")
    axis.set(xlabel="Predicted response", ylabel="Actual response", xlim=(0, 0.6), ylim=(0, 0.6))
    axis.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    axis.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    axis.set_title("Predicted response is far too low in the test period",
                   loc="left", fontsize=12)
    axis.legend(loc="lower right")
    finish(figure, "calibration")


def drift() -> None:
    table = pd.read_csv(SOURCE / "rolling_origin.csv")
    table = table[(table["model"] == "logistic") & table["frozen_auc"].notna()]
    figure, (top, bottom) = plt.subplots(2, 1, figsize=(8, 6.6), sharex=True)
    months = table["period"]
    top.plot(months, table["rule_auc"], color=RULE, label="Simple rule")
    top.plot(months, table["frozen_auc"], color=MODEL, label="Model, trained once")
    top.plot(months, table["retrained_auc"], color=RETRAINED, label="Model, retrained monthly")
    top.axhline(0.5, color=MUTED, linestyle="--", linewidth=1.2, label="Chance")
    top.set(ylabel="Same-month AUC", ylim=(0.45, 0.85))
    top.set_title("Ranking: retraining helps, but does not clearly beat the rule",
                  loc="left", fontsize=12)
    top.legend(ncol=2, loc="upper left", fontsize=9)
    bottom.plot(months, table["actual_rate"], color=INK, label="Actual response")
    bottom.plot(months, table["frozen_mean_predicted"], color=MODEL,
                label="Predicted, trained once")
    bottom.plot(months, table["retrained_mean_predicted"], color=RETRAINED,
                label="Predicted, retrained monthly")
    bottom.set(ylabel="Response rate", ylim=(0, 0.8))
    bottom.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    bottom.set_title("Volume: both versions under-predict as response climbs",
                     loc="left", fontsize=12)
    bottom.legend(ncol=2, loc="upper left", fontsize=9)
    bottom.tick_params(axis="x", rotation=45)
    finish(figure, "drift")


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True)
    gains()
    calibration()
    drift()
