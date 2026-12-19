"""Tie the corrected conclusions to the data. Needs `make model` first."""

import pandas as pd
import pytest

from config import ROOT, get_engine
from features.model_features import load_model_data, split_by_time
from modeling.evaluation import capture
from modeling.train import rule_score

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


def test_numbers_by_group_and_year_in_the_case_study(contacts):
    late = contacts[contacts["contact_year"] > 2008]
    rates = (100 * late.groupby(["poutcome", "contact_year"])["subscribed"].mean()).round(1)
    assert rates["success"].tolist() == [56.8, 77.0]
    assert rates["nonexistent"].tolist() == [18.7, 44.8]
    assert rates["failure"].tolist() == [12.9, 34.6]
    calls = contacts.groupby("contact_year")["campaign"].sum()
    assert round(100 * (1 - calls[2010] / calls[2009])) == 84
    # Subscriptions per 100 calls, for new people in 2009 and 2010.
    new = late[late["poutcome"] == "nonexistent"]
    won = new[new["subscribed"] == 1]["campaign"]
    made = lambda first, last: new["campaign"].clip(upper=last).sub(first - 1).clip(lower=0).sum()
    assert round(100 * won.between(2, 3).sum() / made(2, 3), 1) == 10.0
    assert round(100 * (won > 3).sum() / made(4, 999), 1) == 5.8


def test_documents_round_the_headline_share_from_the_exact_value():
    _, test = split_by_time(load_model_data())
    share = capture(test["subscribed"].to_numpy(), rule_score(test), test["period"].to_numpy(), 0.3)
    for name in ("README.md", "docs/CASE_STUDY.md", "docs/EVIDENCE_REVIEW.md", "docs/model_card.md"):
        assert f"{100 * share:.1f}%" in (ROOT / name).read_text()


def test_rule_and_model_are_nearly_level_with_the_same_information():
    """Comparing the rule with a model that stopped in April 2009 flattered the rule."""
    top = pd.read_csv(SAVED / "fair_comparison.csv").set_index(["score", "metric"])["estimate"]
    rule, model = (100 * top[name, "capture_top_30"] for name in ("rule", "model to 2009"))
    assert 0 <= rule - model < 2
    for name in ("README.md", "docs/CASE_STUDY.md", "docs/EVIDENCE_REVIEW.md", "docs/model_card.md"):
        text = (ROOT / name).read_text()
        assert f"{rule:.1f}%" in text and f"{model:.1f}%" in text


def test_rule_beats_random_order_without_recent_subscribers():
    table = pd.read_csv(SAVED / "without_recent.csv").set_index("score")
    assert table.loc["rule minus random order", "ci_low"] > 0


def test_recent_subscribers_respond_beyond_the_first_days(contacts):
    group = contacts[(contacts["poutcome"] == "success") & (contacts["contact_year"] == 2010)]
    rates = group.groupby(group["pdays"] <= 5)["subscribed"].mean()
    assert abs(rates[True] - rates[False]) < 0.02
