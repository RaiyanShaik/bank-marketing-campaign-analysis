"""The charts that tell the story in the README, and the numbers behind them.

  history_by_year.csv     calls, yeses and response by year and history with the bank
  group_ranking.csv       ages and jobs from most to least likely to say yes, and how much of
                          that is down to the months they were called
  list_slices.csv         calls needed per subscriber in each tenth of the calling list

The gains chart comes from modeling/figures.py. Run with: make analyze
"""

import logging

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from matplotlib.ticker import PercentFormatter

from analysis.campaign_efficiency import ROUNDS, WORKERS
from analysis.significance import load_contacts
from config import ROOT
from features.calling_days import calling_day, resample_days
from features.model_features import split_by_time
from modeling.evaluation import SEED, capture
from modeling.figures import ACCENT, BLACK, DASHBOARD, GREY, GRID, finish
from modeling.train import rule_score

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("story")

RESULTS = ROOT / "docs/results"
HISTORY = {"success": "Recent subscribers", "nonexistent": "New people",
           "failure": "Past refusals"}
TENTHS = np.linspace(0, 1, 11)
# The names the README, the case study and the dashboard use.
NAMES = {"Recent subscribers": "Said yes recently", "New people": "New people",
         "Past refusals": "Said no before"}
EARLY = "#858585"  # the dashboard's grey for calls


def history_by_year(frame: pd.DataFrame) -> pd.DataFrame:
    table = frame.assign(year=frame["period"].str[:4], history=frame["poutcome"].map(HISTORY))
    table = table.groupby(["year", "history"]).agg(
        records=("subscribed", "size"), calls=("campaign", "sum"),
        subscriptions=("subscribed", "sum")).reset_index()
    table["response"] = table["subscriptions"] / table["records"]
    return table


def group_ranking(frame: pd.DataFrame) -> pd.DataFrame:
    """Response of each age band and job, beside the average response of everyone called in
    the same months. If the two are close, the group was mostly called at good times.
    """
    month_average = frame.groupby("period")["subscribed"].transform("mean")
    parts = []
    for trait, column in (("Age", "age_band"), ("Job", "job")):
        groups = frame.assign(month_average=month_average).groupby(column)
        part = groups.agg(
            records=("subscribed", "size"), subscriptions=("subscribed", "sum"),
            response=("subscribed", "mean"), same_months_average=("month_average", "mean"))
        parts.append(part.rename_axis("group").reset_index().assign(trait=trait))
    table = pd.concat(parts)
    table["times_average"] = table["response"] / table["same_months_average"]
    return table.sort_values(["trait", "response"], ascending=[True, False])[
        ["trait", "group", "records", "subscriptions", "response", "same_months_average",
         "times_average"]]


def slices(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Calls made and subscribers won in each tenth of every month's list, in rule order."""
    score, period = rule_score(frame), frame["period"].to_numpy()
    totals = []
    for column in ("campaign", "subscribed"):
        values = frame[column].to_numpy(dtype=float)
        reached = [capture(values, score, period, share) for share in TENTHS[1:]]
        totals.append(np.diff([0, *reached]) * values.sum())
    return totals[0], totals[1]


def list_slices(test: pd.DataFrame) -> pd.DataFrame:
    """Intervals redraw whole calling days within each month."""
    day, period = test["calling_day"].to_numpy(), test["period"].to_numpy()

    def effort(i: int) -> np.ndarray:
        rows = resample_days(day, period, np.random.default_rng([SEED, i]))
        calls, won = slices(test.iloc[rows])
        return calls / won

    draws = Parallel(n_jobs=WORKERS, prefer="threads")(delayed(effort)(i) for i in range(ROUNDS))
    low, high = np.percentile(draws, [2.5, 97.5], axis=0)
    calls, won = slices(test)
    table = pd.DataFrame({
        "list_from": TENTHS[:-1], "list_to": TENTHS[1:], "calls": calls, "subscriptions": won,
        "calls_per_subscription": calls / won, "ci_low": low, "ci_high": high})
    for year, part in test.groupby(test["period"].str[:4]):
        part_calls, part_won = slices(part)
        table[f"calls_per_subscription_{year}"] = part_calls / part_won
    return table


def clean(axis: plt.Axes, title: str) -> None:
    """Bars carry their own labels, so the value axis and grid are not needed."""
    axis.set_title(title, loc="left", fontsize=11, color=BLACK)
    axis.grid(False)
    axis.set_yticks([])
    axis.spines["left"].set_visible(False)
    axis.tick_params(length=0)


@plt.rc_context(DASHBOARD)
def draw_years(table: pd.DataFrame) -> None:
    years = table.groupby("year")[["records", "subscriptions"]].sum()
    labels = ["2008\n(from May)", "2009", "2010\n(to November)"]
    figure, axes = plt.subplots(1, 2, figsize=(8, 3.8))
    for axis, values, title, text in (
        (axes[0], years["subscriptions"] / years["records"], "Success rate (subscriptions ÷ contacts)", "{:.1%}"),
        (axes[1], years["subscriptions"], "Subscriptions", "{:,.0f}")):
        bars = axis.bar(labels, values, width=0.6, color=[GREY, GREY, ACCENT])
        axis.bar_label(bars, [text.format(value) for value in values], padding=3, color=BLACK)
        axis.margins(y=0.12)
        clean(axis, title)
    figure.suptitle("2010 had the best success rate, but about half of 2009's subscriptions",
                    x=0.02, ha="left", fontsize=12.5, fontweight="bold")
    finish(figure, "story_years")


@plt.rc_context(DASHBOARD)
def draw_groups(table: pd.DataFrame) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(9.5, 5), sharex=True)
    for axis, trait in zip(axes, ("Age", "Job")):
        rows = table[(table["trait"] == trait) & (table["group"] != "unknown")][::-1]
        names = rows["group"].str.replace("admin.", "admin", regex=False).str.capitalize()
        axis.hlines(names, rows["same_months_average"], rows["response"], color=GRID, linewidth=4)
        axis.scatter(rows["same_months_average"], names, s=62, color=GREY, zorder=3,
                     edgecolor="white", label="Everyone called in the same months")
        axis.scatter(rows["response"], names, s=62, color=ACCENT, zorder=4,
                     edgecolor="white", label="This group")
        axis.set_title(trait, loc="left", fontsize=11)
        axis.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        axis.set(xlim=(0, 0.52), xlabel="Success rate")
        axis.grid(axis="y", visible=False)
        axis.tick_params(axis="y", length=0, labelcolor=BLACK)
        axis.spines["left"].set_visible(False)
    axes[1].legend(loc="lower right", fontsize=9, frameon=True, facecolor="white",
                   edgecolor="white", framealpha=1)
    figure.suptitle("People 65+ and students look best, but they were mostly called in good months",
                    x=0.02, ha="left", fontsize=12.5, fontweight="bold")
    finish(figure, "story_groups")


@plt.rc_context(DASHBOARD)
def draw_history(table: pd.DataFrame) -> None:
    rows = table[table["year"] == "2010"].set_index("history").loc[list(HISTORY.values())]
    figure, axis = plt.subplots(figsize=(7, 3.6))
    bars = axis.bar(rows.index.map(NAMES), rows["response"], width=0.55, color=[ACCENT, GREY, GREY])
    axis.bar_label(bars, [f"{value:.0%}" for value in rows["response"]], padding=3, color=BLACK,
                   fontsize=12)
    axis.margins(y=0.12)
    clean(axis, "Success rate in 2010")
    axis.tick_params(axis="x", labelcolor=BLACK)
    figure.suptitle("People who said yes recently are the most likely to subscribe", x=0.02, ha="left", fontsize=12.5, fontweight="bold")
    finish(figure, "story_history")


@plt.rc_context(DASHBOARD)
def draw_slices(table: pd.DataFrame) -> None:
    labels = [f"{low:.0%}–{high:.0%}".replace("%–", "–")
              for low, high in zip(table["list_from"], table["list_to"])]
    values = table["calls_per_subscription"]
    figure, axis = plt.subplots(figsize=(8.5, 4.2))
    axis.bar(labels, values, width=0.7, color=[EARLY] * 6 + [ACCENT] * 4)
    axis.errorbar(labels, values, yerr=[values - table["ci_low"], table["ci_high"] - values],
                  fmt="none", ecolor=BLACK, elinewidth=1.2, capsize=3)
    for place, value in enumerate(values):
        axis.text(place, 0.35, f"{value:.1f}", ha="center", color="white", fontweight="bold")
    clean(axis, "Calls per subscription, by part of the list (lines show the likely range)")
    axis.set_xlabel("Part of each month's list, in the suggested order")
    axis.tick_params(axis="x", labelsize=9)
    figure.suptitle("After about 60% of the list, each yes takes far more calls",
                    x=0.02, ha="left", fontsize=12.5, fontweight="bold")
    finish(figure, "story_slices")


def main() -> None:
    frame = load_contacts()
    frame["calling_day"] = calling_day(frame)
    _, test = split_by_time(frame)
    tables = {"history_by_year": history_by_year(frame), "group_ranking": group_ranking(frame),
              "list_slices": list_slices(test)}
    for name, table in tables.items():
        table.to_csv(RESULTS / f"{name}.csv", index=False,
                     float_format="%.6g" if name == "list_slices" else "%.4g")  # shown to 0.1: 12.249
        log.info("saved docs/results/%s.csv (%d rows)", name, len(table))
    draw_years(tables["history_by_year"])
    draw_groups(tables["group_ranking"])
    draw_history(tables["history_by_year"])
    draw_slices(tables["list_slices"])


if __name__ == "__main__":
    main()
