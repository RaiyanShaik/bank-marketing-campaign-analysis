"""Tie the corrected conclusions to the data. Needs `make model` first."""

import pandas as pd
import pytest

from config import ROOT, get_engine

SAVED = ROOT / "docs/evidence"


@pytest.fixture(scope="module")
def contacts() -> pd.DataFrame:
    return pd.read_sql(
        "SELECT * FROM analytics.fct_campaign_contacts JOIN analytics.fct_campaign_outcomes USING (contact_id)",
        get_engine())


def test_2010_won_about_half_of_2009(contacts):
    won = contacts[contacts["subscribed"] == 1]
    same_months = won[won["contact_month"].between(3, 11)]
    for frame in (won, same_months):
        counts = frame["contact_year"].value_counts()
        assert counts[2010] / counts[2009] == pytest.approx(0.5, abs=0.02)


def test_every_past_subscriber_was_contacted_recently(contacts):
    days = contacts.loc[contacts["poutcome"] == "success", "pdays"]
    assert days.notna().all() and days.max() == 27 and days.median() == 5


def test_calls_after_the_tenth_were_almost_all_in_2008(contacts):
    late = (contacts["campaign"] - 10).clip(lower=0).groupby(contacts["contact_year"]).sum()
    assert late[2008] / late.sum() > 0.97


def test_rule_claims_match_saved_results():
    table = pd.read_csv(SAVED / "rule_by_evidence.csv").set_index(["records", "score", "metric"])
    top = lambda records, score: table.loc[(records, score, "capture_top_30")]
    assert top("2010 only", "full rule")["estimate"] == pytest.approx(0.446, abs=0.001)
    assert top("2010 only", "full rule minus model")["ci_low"] > 0
    # Without hindsight the rule loses on the whole test period. The documents must say so.
    assert top("test period", "rule without hindsight minus model")["ci_high"] < 0
    support = pd.read_csv(SAVED / "rule_support.csv")
    assert ((support["ci_low"] > 1) | (support["ci_high"] < 1)).all()


def test_under_35_advantage_reverses_in_2010():
    table = pd.read_csv(SAVED / "age_by_year.csv").set_index("comparison")
    assert table.loc["under 35 vs 35 to 59, 2009", "ci_low"] > 1
    assert table.loc["under 35 vs 35 to 59, 2010", "ci_high"] < 1


def test_recent_refusals_are_an_exception():
    table = pd.read_csv(SAVED / "recent_contact.csv").set_index("comparison")
    assert table.loc["recent refusals vs new", "count"] == 142
    assert table["ci_low"].min() > 1
