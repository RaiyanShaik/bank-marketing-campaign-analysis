"""Check the call-level table and the two claims made from it. Needs `make analyze` first."""

import pandas as pd
import pytest

from analysis.audience_insights import call_table, rule_with_age
from analysis.significance import load_contacts
from config import ROOT
from modeling.train import rule_score


@pytest.fixture(scope="module")
def contacts() -> pd.DataFrame:
    return load_contacts()


def test_call_table_keeps_the_source_totals(contacts):
    calls = call_table(contacts)
    assert len(calls) == 105_754
    assert calls["said_yes"].sum() == 4_640


def test_age_only_reorders_new_people_and_never_jumps_a_rule_level(contacts):
    plain, aged = rule_score(contacts), rule_with_age(contacts)
    changed = aged != plain
    assert (contacts.loc[changed, "poutcome"] == "nonexistent").all()
    levels = sorted(set(plain))
    for lower, upper in zip(levels, levels[1:]):
        assert aged[plain == lower].max() < aged[plain == upper].min()


def test_age_improves_the_rule():
    table = pd.read_csv(ROOT / "docs/results/rule_with_age.csv")
    gaps = table[table["score"] == "rule_with_age minus simple_rule"]
    assert len(gaps) == 4 and (gaps["ci_low"] > 0).all()


def test_repeat_calls_to_past_subscribers_beat_a_new_person():
    table = pd.read_csv(ROOT / "docs/results/repeat_calls.csv")
    versus_new = table[table["comparison"].str.contains("vs new person")]
    assert len(versus_new) == 3 and (versus_new["ci_low"] > 1).all()


def test_half_of_lost_past_subscribers_got_one_call(contacts):
    lost = contacts[(contacts["poutcome"] == "success") & (contacts["period"] >= "2009")
                    & (contacts["subscribed"] == 0)]
    assert len(lost) == 447 and (lost["campaign"] == 1).sum() == 225


def test_older_group_is_not_a_finding_without_retired_people():
    """The README says so: under 35 holds on its own, 60 and over does not."""
    table = pd.read_csv(ROOT / "docs/results/age_checks.csv").set_index(["check", "age"])["ci_low"]
    assert (table["same month and channel"] > 1).all()
    strict = table["also without students and retired"]
    assert strict["under 35"] > 1 > strict["60 and over"]


def test_rule_saves_calls_as_well_as_people():
    table = pd.read_csv(ROOT / "docs/results/rule_effort.csv").query("share_of_people == 0.3")
    table = table.set_index("order")
    assert table.loc["simple_rule", "share_of_calls"] < 0.3
    assert (table.loc["simple_rule", "calls_per_subscription"]
            < table.loc["random", "calls_per_subscription"])
