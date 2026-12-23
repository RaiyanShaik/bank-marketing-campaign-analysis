"""Write the summary files behind the three Tableau pages to tableau/exports/.

Files hold counts, not rates, wherever possible, so Tableau can add them up correctly under
any filter. Nothing here is at the level of one person. Run with: make export
"""

import logging

import numpy as np
import pandas as pd

from analysis.audience_insights import call_table
from analysis.significance import load_contacts
from config import ROOT, get_engine
from features.model_features import load_model_data, split_by_time
from modeling.evaluation import gains_table
from modeling.train import rule_score

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("export_tableau")

OUTPUT = ROOT / "tableau/exports"
HISTORY = {"success": "Recent subscriber", "nonexistent": "New person", "failure": "Past refusal"}
CHANNEL = {"cellular": "Mobile", "telephone": "Landline"}
# The dashboards use the same names as the case study.
ODDS_LABELS = {
    "Previous subscribers vs never contacted": "Recent subscribers vs new people",
    "Previous refusals vs never contacted": "Past refusals vs new people",
    "Cellular vs telephone": "Mobile vs landline"}
COUNTS = {"records": ("subscribed", "size"), "calls": ("campaign", "sum"),
          "subscriptions": ("subscribed", "sum")}


def add_labels(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.assign(
        year=frame["period"].str[:4].astype(int),
        history=frame["poutcome"].map(HISTORY), channel=frame["contact"].map(CHANNEL),
        job_label=frame["job"].str.replace("admin.", "administration").str.capitalize(),
        age_group=np.select([frame["age"] < 35, frame["age"] < 60],
                            ["Under 35", "35 to 59"], "60 and over"))


def campaign_monthly(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.groupby(["period", "year", "history", "channel"]).agg(**COUNTS).reset_index()


def response_segments(frame: pd.DataFrame) -> pd.DataFrame:
    """Counts by segment, with the subscriptions expected at each month's average rate."""
    new = frame[frame["poutcome"] == "nonexistent"]
    parts = []
    for segment_type, column, base in (
        ("Contact history", "history", frame), ("Channel", "channel", frame),
        ("Job", "job_label", frame), ("Age (new people only)", "age_group", new),
    ):
        base = base.assign(expected=base.groupby("period")["subscribed"].transform("mean"))
        part = base.groupby(["year", column]).agg(
            **COUNTS, expected_subscriptions=("expected", "sum")).reset_index()
        parts.append(part.rename(columns={column: "segment"}).assign(segment_type=segment_type))
    table = pd.concat(parts, ignore_index=True)
    # Each segment's share of its own year, so groups are not compared across better and worse years.
    within = table.groupby(["segment_type", "year"])
    table["record_share"] = table["records"] / within["records"].transform("sum")
    table["subscription_share"] = table["subscriptions"] / within["subscriptions"].transform("sum")
    return table[["segment_type", "segment", "year", *COUNTS, "expected_subscriptions",
                  "record_share", "subscription_share"]]


def repeat_calls(frame: pd.DataFrame) -> pd.DataFrame:
    calls = call_table(frame)
    calls["call_number"] = np.where(
        calls["call_number"] >= 4, "4 or more", calls["call_number"].astype(str))
    return calls.groupby(["year", "history", "call_number"]).agg(
        calls=("said_yes", "size"), subscriptions=("said_yes", "sum")).reset_index()


def targeting(steps: int) -> pd.DataFrame:
    """Test period only, so the model is judged on records it never saw."""
    _, test = split_by_time(load_model_data())
    stored = pd.read_sql(
        "SELECT contact_id, score FROM analytics.model_scores ORDER BY contact_id", get_engine())
    if stored["contact_id"].tolist() != test["contact_id"].tolist():
        raise RuntimeError("analytics.model_scores is out of date: run make model")
    y, period = test["subscribed"].to_numpy(), test["period"].to_numpy()
    tables = [
        gains_table(y, score, period, steps).assign(approach=name)
        for name, score in (
            ("Simple rule", rule_score(test)), ("Model", stored["score"].to_numpy()),
            ("Random order", np.zeros(len(test))))]
    return pd.concat(tables)[[
        "approach", "step", "share_called", "contacts", "subscribers", "response_rate", "lift",
        "cumulative_contacts", "cumulative_subscribers", "recall", "precision"]]


def call_list_plan(gains: pd.DataFrame) -> pd.DataFrame:
    """What each calling order wins when only 20, 30 or 50% of every month's list is called."""
    table = gains[gains["approach"].isin(["Simple rule", "Model", "Random order"])
                  & gains["share_called"].round(2).isin([0.2, 0.3, 0.5])].copy()
    everyone = round(gains["cumulative_subscribers"].max())
    table["list_called"] = (table["share_called"] * 100).round().astype(int).astype(str) + "%"
    table["people_called"] = table["cumulative_contacts"].round().astype(int)
    table["subscribers_reached"] = table["cumulative_subscribers"].round().astype(int)
    table["subscribers_missed"] = everyone - table["subscribers_reached"]
    random = table[table["approach"] == "Random order"].set_index("list_called")
    table["extra_vs_random"] = table["subscribers_reached"] - table["list_called"].map(
        random["subscribers_reached"])
    # Calls were counted for the rule and random order only, so the model's cell stays empty.
    effort = pd.read_csv(ROOT / "docs/results/rule_effort.csv").assign(
        approach=lambda d: d["order"].map({"simple_rule": "Simple rule", "random": "Random order"}),
        list_called=lambda d: (d["share_of_people"] * 100).round().astype(int).astype(str) + "%")
    table = table.merge(effort[["approach", "list_called", "calls_per_subscription"]],
                        on=["approach", "list_called"], how="left")
    return table[["list_called", "approach", "people_called", "subscribers_reached",
                  "subscribers_missed", "extra_vs_random", "calls_per_subscription"]]


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    frame = add_labels(load_contacts())
    odds = pd.read_csv(ROOT / "docs/results/calling_day_check.csv")[
        ["comparison", "month_odds_ratio", "day_ci_low", "day_ci_high", "still_clear"]]
    gains = targeting(20)
    for name, table in {
        "campaign_monthly": campaign_monthly(frame),
        "response_segments": response_segments(frame),
        "repeat_calls": repeat_calls(frame),
        "same_month_odds": odds.assign(
            comparison=odds["comparison"].replace(ODDS_LABELS),
            still_clear=odds["still_clear"].map({True: "Clear", False: "Not clear"})),
        "targeting_gains": gains,
        "call_list_plan": call_list_plan(gains),
        "targeting_deciles": targeting(10),
        "calibration": pd.read_csv(ROOT / "docs/model/calibration.csv"),
    }.items():
        if "period" in table:
            table["period"] = table["period"].str[:7] + "-01"
        table.to_csv(OUTPUT / f"{name}.csv", index=False, float_format="%.6g")
        log.info("saved tableau/exports/%s.csv (%d rows)", name, len(table))


if __name__ == "__main__":
    main()
