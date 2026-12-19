"""Check the calling-day method, then the claims the README makes from it.

Needs `make analyze` first.
"""

import numpy as np
import pandas as pd
import pytest

from analysis.campaign_efficiency import month_odds_ratio, pair_masks
from analysis.significance import compare, load_contacts
from config import ROOT, get_engine
from features.calling_days import calling_day, resample_days


@pytest.fixture(scope="module")
def contacts() -> pd.DataFrame:
    frame = load_contacts()
    frame["calling_day"] = calling_day(frame)
    return frame


def saved(name: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / "docs/results" / f"{name}.csv")


def test_calling_day_by_hand():
    """Artificial rows: a new day starts when the weekday or the month changes."""
    frame = pd.DataFrame({
        "day_of_week": ["mon", "mon", "tue", "tue", "mon"],
        "period": ["a", "a", "a", "b", "b"]})
    assert calling_day(frame).tolist() == [1, 1, 2, 3, 4]


def test_resampling_keeps_days_whole_and_inside_their_month(contacts):
    day, period = contacts["calling_day"].to_numpy(), contacts["period"].to_numpy()
    rows = resample_days(day, period, np.random.default_rng(1))
    size = np.bincount(day)
    drawn = np.bincount(day[rows], minlength=len(size))
    assert (drawn[1:] % size[1:] == 0).all()
    days = pd.DataFrame({"day": day, "period": period}).drop_duplicates()
    picks = (drawn[days["day"]] / size[days["day"]]).astype(int)
    assert (pd.Series(picks).groupby(days["period"].to_numpy()).sum()
            == days.groupby("period").size()).all()


def test_fast_odds_ratio_matches_the_day_2_method(contacts):
    month, names = pd.factorize(contacts["period"])
    first, second = pair_masks(contacts, "contact", "cellular", "telephone")
    value = month_odds_ratio(
        contacts["subscribed"].to_numpy(), first, second, month, len(names))
    expected = compare(contacts, "contact", "cellular", "telephone")["month_odds_ratio"]
    assert value == pytest.approx(expected)


def test_headline_findings_survive_grouping_by_day():
    table = saved("calling_day_check").set_index("comparison")["still_clear"]
    assert table[["Previous subscribers vs never contacted", "Cellular vs telephone",
                  "Previous refusals vs never contacted", "11+ calls vs 1 call"]].all()


def test_weekday_is_not_a_finding():
    """It looks clear only if people called on one day are treated as independent."""
    table = saved("weekday_check")
    grouped = table[table["method"] == "grouped by calling day"]
    assert len(grouped) == 4 and (grouped["p_value"] > 0.05).all()


def test_busier_days_go_with_lower_response_even_for_single_calls():
    table = saved("daily_volume").set_index("records_used")
    assert (table.loc[["all", "called once only", "2008", "2009"], "ci_high"] < 1).all()
    assert table.loc["2010", "ci_high"] > 1  # the README says it is not clear in 2010


def test_calls_per_subscription_from_the_source_totals():
    table = pd.read_sql(
        """SELECT contact_year, SUM(campaign) AS calls, SUM(subscribed) AS subs
           FROM staging.stg_bank_marketing GROUP BY contact_year ORDER BY contact_year""",
        get_engine()).astype(int)
    assert table["calls"].sum() == 105_754 and table["subs"].sum() == 4_640
    assert (table["calls"] / table["subs"]).round(1).tolist() == [57.9, 10.9, 3.7]
