"""Check the same-month method on a tiny made-up example, then on the real data."""

import pandas as pd
import pytest

from analysis.significance import compare, load_contacts, run_regression


@pytest.fixture(scope="module")
def contacts() -> pd.DataFrame:
    return load_contacts()


def test_timing_alone_does_not_create_a_same_month_effect():
    """Artificial rows: both groups respond equally within each month (80%, then 10%),
    but group a is contacted mostly in the good month, so it looks far better overall."""
    rows = []
    for period, group, yes, no in [
        ("good", "a", 80, 20), ("good", "b", 8, 2),
        ("bad", "a", 1, 9), ("bad", "b", 10, 90),
    ]:
        rows += [(period, group, 1)] * yes + [(period, group, 0)] * no
    frame = pd.DataFrame(rows, columns=["period", "channel", "subscribed"])
    result = compare(frame, "channel", "a", "b")
    assert result["raw_odds_ratio"] == pytest.approx(81 * 92 / (29 * 18))
    assert result["month_odds_ratio"] == pytest.approx(1.0)
    assert result["p_value"] > 0.9


@pytest.mark.parametrize("group,other,column", [
    ("success", "nonexistent", "poutcome"),
    ("failure", "nonexistent", "poutcome"),
    ("cellular", "telephone", "contact"),
])
def test_same_month_odds_ratio_matches_the_formula(contacts, group, other, column):
    """Mantel-Haenszel by hand: sum(ad/n) / sum(bc/n) over months."""
    top = bottom = 0.0
    for _, month in contacts.groupby("period"):
        first = month.loc[month[column] == group, "subscribed"]
        second = month.loc[month[column] == other, "subscribed"]
        if len(first) and len(second):
            n = len(first) + len(second)
            top += first.sum() * (1 - second).sum() / n
            bottom += (1 - first).sum() * second.sum() / n
    result = compare(contacts, column, group, other)
    assert result["month_odds_ratio"] == pytest.approx(top / bottom)
    assert result["ci_low"] < result["month_odds_ratio"] < result["ci_high"]


def test_previous_refusals_reverse_once_month_is_held_constant(contacts):
    """The README relies on this reversal, so fail loudly if it ever stops being true."""
    result = compare(contacts, "poutcome", "failure", "nonexistent")
    assert result["raw_odds_ratio"] > 1 > result["ci_high"]


def test_regression_converges_and_uses_no_post_contact_columns(contacts):
    results = run_regression(contacts)  # raises if it does not converge
    assert not results.isna().any().any()
    assert not set(results["trait"]) & {"duration", "campaign", "calls"}
