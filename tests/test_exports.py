"""The dashboard files must add up to the source totals. Needs `make export` first."""

import pandas as pd
import pytest

from config import ROOT

TOTALS = {"records": 41_188, "calls": 105_754, "subscriptions": 4_640}


def export(name: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / "tableau/exports" / f"{name}.csv")


def test_monthly_file_matches_the_source():
    table = export("campaign_monthly")
    assert table[list(TOTALS)].sum().to_dict() == TOTALS
    assert not table.duplicated(["period", "history", "channel"]).any()
    assert table["period"].nunique() == 26


def test_each_segment_type_matches_the_source():
    for segment_type, part in export("response_segments").groupby("segment_type"):
        totals = part[list(TOTALS)].sum().to_dict()
        if segment_type == "Age (new people only)":
            assert totals["records"] == 35_563
        else:
            assert totals == TOTALS
        # Expected subscriptions only redistribute the total between segments.
        assert part["expected_subscriptions"].sum() == pytest.approx(
            totals["subscriptions"], abs=0.1)


def test_repeat_calls_match_the_source():
    table = export("repeat_calls")
    assert table["calls"].sum() == TOTALS["calls"]
    assert table["subscriptions"].sum() == TOTALS["subscriptions"]


def test_targeting_matches_the_model_results():
    gains, decile = export("targeting_gains"), export("targeting_deciles")
    saved = pd.read_csv(ROOT / "docs/model/model_vs_rule.csv").set_index(["score", "metric"])
    for approach, score in (("Simple rule", "simple_rule"), ("Model", "logistic_customer")):
        row = gains[(gains["approach"] == approach) & (gains["step"] == 6)].iloc[0]
        assert row["share_called"] == pytest.approx(0.3)
        assert row["recall"] == pytest.approx(
            saved.loc[(score, "capture_top_30"), "estimate"], abs=1e-3)
    random = decile[decile["approach"] == "Random order"]
    assert random["lift"].tolist() == pytest.approx([1.0] * 10)


def test_exports_hold_no_person_level_rows():
    for path in (ROOT / "tableau/exports").glob("*.csv"):
        table = pd.read_csv(path)
        assert len(table) < 300 and "contact_id" not in table


def test_call_list_plan_adds_up():
    plan, gains = export("call_list_plan"), export("targeting_gains")
    assert len(plan) == 9
    assert (plan["subscribers_reached"] + plan["subscribers_missed"]).unique().tolist() == [3_034]
    found = gains.assign(share=gains["share_called"].round(2)).set_index(["approach", "share"])
    for row in plan.itertuples():
        saved = found.loc[(row.approach, int(row.list_called[:-1]) / 100)]
        assert row.subscribers_reached == pytest.approx(saved["cumulative_subscribers"], abs=0.51)
    rule = plan[(plan["approach"] == "Simple rule") & (plan["list_called"] == "30%")].iloc[0]
    assert rule["extra_vs_random"] == 342
    assert rule["calls_per_subscription"] == pytest.approx(6.03, abs=0.01)


def test_segment_shares_add_to_one_each_year():
    shares = export("response_segments").groupby(["segment_type", "year"])[
        ["record_share", "subscription_share"]].sum()
    assert shares.to_numpy() == pytest.approx(1, abs=1e-4)


def test_withdrawn_age_rule_is_not_offered():
    """Under-35s first reversed in 2010 (docs/EVIDENCE_REVIEW.md), so no dashboard shows it."""
    for name in ("targeting_gains", "targeting_deciles"):
        table = pd.read_csv(ROOT / f"tableau/exports/{name}.csv")
        assert set(table["approach"]) == {"Simple rule", "Model", "Random order"}
