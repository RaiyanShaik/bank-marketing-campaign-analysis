"""Write the summary files behind the three Tableau pages to tableau/exports/.

Files hold counts, not rates, wherever possible, so Tableau can add them up correctly under
any filter. Nothing here is at the level of one person. Run with: make export
"""

import logging

import numpy as np
import pandas as pd

from analysis.audience_insights import call_table, rule_with_age
from analysis.significance import load_contacts
from config import ROOT, get_engine
from features.model_features import load_model_data, split_by_time
from modeling.evaluation import gains_table
from modeling.train import rule_score

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("export_tableau")

OUTPUT = ROOT / "tableau/exports"
HISTORY = {"success": "Past subscriber", "nonexistent": "New person", "failure": "Past refusal"}
CHANNEL = {"cellular": "Mobile", "telephone": "Landline"}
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
    return pd.concat(parts)[["segment_type", "segment", "year", *COUNTS,
                             "expected_subscriptions"]]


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
            ("Random order", np.zeros(len(test))), ("Rule with age", rule_with_age(test)))]
    return pd.concat(tables)[[
        "approach", "step", "share_called", "contacts", "subscribers", "response_rate", "lift",
        "cumulative_contacts", "cumulative_subscribers", "recall", "precision"]]


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    frame = add_labels(load_contacts())
    odds = pd.read_csv(ROOT / "docs/calling_day_check.csv")[
        ["comparison", "month_odds_ratio", "day_ci_low", "day_ci_high", "still_clear"]]
    for name, table in {
        "campaign_monthly": campaign_monthly(frame),
        "response_segments": response_segments(frame),
        "repeat_calls": repeat_calls(frame),
        "same_month_odds": odds.assign(
            still_clear=odds["still_clear"].map({True: "Clear", False: "Not clear"})),
        "targeting_gains": targeting(20),
        "targeting_deciles": targeting(10),
        "calibration": pd.read_csv(ROOT / "docs/model/calibration.csv"),
    }.items():
        if "period" in table:
            table["period"] = table["period"].str[:7] + "-01"
        table.to_csv(OUTPUT / f"{name}.csv", index=False, float_format="%.6g")
        log.info("saved tableau/exports/%s.csv (%d rows)", name, len(table))


if __name__ == "__main__":
    main()
