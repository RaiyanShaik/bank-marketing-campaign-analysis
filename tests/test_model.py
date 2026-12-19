"""Guard against leakage and time travel, and tie every saved number to the stored scores.

Needs `make model` first.
"""

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from config import ROOT, get_engine
from features.model_features import (
    FEATURE_SETS, POST_CONTACT, SENSITIVITY_SETS, load_model_data, split_by_time,
)
from modeling.evaluation import capture, same_month_auc, summarize
from modeling.select_model import FOLDS, MIN_GAIN, choose, fit_predict

SAVED = ROOT / "docs/model"


@pytest.fixture(scope="module")
def frame() -> pd.DataFrame:
    return load_model_data()


@pytest.fixture(scope="module")
def stored() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM analytics.model_scores ORDER BY contact_id", get_engine())


def test_no_feature_set_uses_anything_known_after_the_call(frame):
    for columns in FEATURE_SETS.values():
        assert not set(columns) & POST_CONTACT
    assert "duration" not in frame.columns  # never even loaded
    for name, columns in SENSITIVITY_SETS.items():
        assert "campaign" in name and set(columns) & POST_CONTACT == {"campaign"}


def test_training_ends_before_testing_starts(frame):
    train, test = split_by_time(frame)
    assert len(train) + len(test) == len(frame) == 41_188
    assert train["contact_id"].max() < test["contact_id"].min()
    assert train["period"].max() <= test["period"].min()
    with pytest.raises(ValueError):
        split_by_time(frame.iloc[::-1])


def test_selection_folds_train_only_on_earlier_months(frame):
    train, _ = split_by_time(frame)
    for months in FOLDS:
        earlier = train[train["period"] < months[0]]
        check = train[train["period"].isin(months)]
        assert len(check) and earlier["contact_id"].max() < check["contact_id"].min()


def test_same_month_auc_ignores_timing():
    """Artificial rows: a score that only knows which month is good ranks nobody."""
    y = np.array([1, 1, 1, 0, 1, 0, 0, 0])
    period = np.array(["good"] * 4 + ["bad"] * 4)
    score = np.where(period == "good", 0.9, 0.1)
    assert roc_auc_score(y, score) == pytest.approx(0.75)
    assert same_month_auc(y, score, period) == pytest.approx(0.5)


def test_capture_by_hand():
    """Artificial rows. Calling half of each month's list: both subscribers in month a are
    ranked first; in month b all scores tie, so half of its subscribers are expected."""
    y = np.array([0, 1, 1, 0, 1, 0, 1, 0])
    period = np.array(["a"] * 4 + ["b"] * 4)
    score = np.array([0.1, 0.9, 0.8, 0.2, 0.5, 0.5, 0.5, 0.5])
    assert capture(y, score, period, 0.5) == pytest.approx((2 + 1) / 4)
    assert capture(y, score, period, 0.25) == pytest.approx((1 + 0.5) / 4)
    assert capture(y, score, period, 1.0) == pytest.approx(1.0)


def test_boosting_must_clearly_beat_the_baseline():
    def pick(gain):
        return choose(pd.DataFrame({
            "model": ["boosting", "logistic"], "mean_same_month_auc": [0.6 + gain, 0.6],
        }))["model"]
    assert pick(MIN_GAIN / 2) == "logistic"
    assert pick(MIN_GAIN * 2) == "boosting"


def test_stored_scores_cover_exactly_the_test_rows(frame, stored):
    _, test = split_by_time(frame)
    assert stored["contact_id"].tolist() == test["contact_id"].tolist()


def test_saved_metrics_match_the_stored_scores(frame, stored):
    _, test = split_by_time(frame)
    saved = pd.read_csv(SAVED / "test_metrics.csv").query("chosen").iloc[0]
    assert saved["variant"] == stored["model_name"].unique().item()
    y = test["subscribed"].to_numpy()
    actual = summarize(y, stored["score"].to_numpy(), test["period"].to_numpy(),
                       saved["threshold"])
    for metric, value in actual.items():
        assert value == pytest.approx(saved[metric], rel=2e-3), metric


def test_retraining_gives_the_same_scores(frame, stored):
    """Reproducibility: refit the chosen model and compare with the database."""
    train, test = split_by_time(frame)
    saved = pd.read_csv(SAVED / "selection.csv").query(
        "model == 'logistic' and features == 'customer'").iloc[0]
    assert stored["model_name"].iloc[0] == "logistic_customer"
    again = fit_predict("logistic", FEATURE_SETS["customer"],
                        {"alpha": int(saved["settings"].split(":")[1].strip(" }"))}, train, test)
    assert np.allclose(again, stored["score"], atol=1e-8)


def test_model_does_not_beat_the_simple_rule():
    """The README and model card say so; fail loudly if a change makes that untrue."""
    for name in ("model_vs_rule", "retrained_vs_rule", "retrained_vs_rule_2010"):
        table = pd.read_csv(SAVED / f"{name}.csv")
        gaps = table[table["score"].str.contains(" minus ")]
        assert len(gaps) and not (gaps["ci_low"] > 0).any()
