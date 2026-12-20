"""Check the numbers behind the story charts. The saved files come from `make analyze`."""

import pandas as pd
import pytest

from analysis.story import group_ranking, history_by_year
from config import ROOT


def saved(name: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / "docs/results" / f"{name}.csv")


def test_group_ranking_by_hand():
    """Artificial rows: older people do no better than others, but were called in the good month."""
    frame = pd.DataFrame({
        "period": ["2009-01-01"] * 4 + ["2009-02-01"] * 4,
        "age_band": ["65+", "65+", "25-34", "25-34", "65+", "25-34", "25-34", "25-34"],
        "job": ["retired"] * 8,
        "subscribed": [1, 0, 1, 0, 0, 0, 0, 0]})
    table = group_ranking(frame).set_index("group")
    assert table.loc["65+", "response"] == pytest.approx(1 / 3)
    assert table.loc["25-34", "response"] == pytest.approx(1 / 5)
    assert table.loc["65+", "times_average"] == pytest.approx(1)
    assert table.loc["25-34", "times_average"] == pytest.approx(1)


def test_history_by_year_by_hand():
    frame = pd.DataFrame({
        "period": ["2009-01-01", "2009-05-01", "2010-01-01"], "poutcome": ["success"] * 3,
        "campaign": [2, 3, 1], "subscribed": [1, 0, 1]})
    table = history_by_year(frame)
    assert table["calls"].tolist() == [5, 1] and table["response"].tolist() == [0.5, 1]


def test_yearly_totals_match_the_source():
    years = saved("history_by_year").groupby("year")[["records", "calls", "subscriptions"]].sum()
    assert years.sum().tolist() == [41_188, 105_754, 4_640]
    assert years["subscriptions"].tolist() == [1_339, 2_228, 1_073]


def test_groups_cover_everyone_and_the_gap_is_mostly_timing():
    table = saved("group_ranking")
    assert table.groupby("trait")["records"].sum().tolist() == [41_188, 41_188]
    best = table[table["group"].isin(["65+", "student", "retired"])]
    assert best["times_average"].between(1.11, 1.13).all()


def test_the_last_part_of_the_list_takes_more_calls():
    table = saved("list_slices")
    assert table["subscriptions"].sum() == pytest.approx(3_034, abs=1)
    assert table["calls"].sum() == pytest.approx(25_942, abs=5)
    last = table["list_from"] >= 0.6
    for column in [c for c in table if c.startswith("calls_per_subscription")]:
        assert table.loc[last, column].min() > table.loc[~last, column].max()
    ends = table[last][["calls", "subscriptions"]].sum()
    assert ends["calls"] / table["calls"].sum() == pytest.approx(0.41, abs=0.005)
    assert ends["subscriptions"] / table["subscriptions"].sum() == pytest.approx(0.28, abs=0.005)


def test_slices_agree_with_the_saved_effort_of_the_rule():
    top = saved("list_slices").head(3)[["calls", "subscriptions"]].sum()
    assert top["calls"] / top["subscriptions"] == pytest.approx(6.034, abs=0.01)
