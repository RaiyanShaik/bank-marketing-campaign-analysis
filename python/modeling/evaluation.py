"""Measure how well a score ranks people, how many subscribers it finds, and its accuracy.

Response rates differ greatly between months, so a pooled ROC-AUC rewards recognising good
months. A call list is drawn up inside one month, so the main measure here is the
same-month AUC: the chance that a subscriber outranks a non-subscriber of the same month.
"""

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import (
    average_precision_score, brier_score_loss, confusion_matrix, f1_score,
    precision_recall_curve, precision_score, recall_score, roc_auc_score,
)

from features.calling_days import resample_days

SEED = 42


def same_month_auc(y: np.ndarray, score: np.ndarray, period: np.ndarray) -> float:
    """ROC-AUC within each month, weighted by the subscriber/non-subscriber pairs in it."""
    total = weight = 0.0
    for month in np.unique(period):
        rows = period == month
        pairs = y[rows].sum() * (1 - y[rows]).sum()
        if pairs:
            total += pairs * roc_auc_score(y[rows], score[rows])
            weight += pairs
    return total / weight


def rank_share(score: np.ndarray, period: np.ndarray | None = None, seed: int = SEED) -> np.ndarray:
    """Place in the call list from just above 0 (call first) to 1 (call last).

    With period, each month gets its own list. Equal scores are ordered at random.
    """
    noise = np.random.default_rng(seed).random(len(score))
    frame = pd.DataFrame({
        "score": -np.asarray(score), "noise": noise,
        "period": 0 if period is None else period})
    order = frame.sort_values(["period", "score", "noise"]).index
    place = frame.loc[order].groupby("period").cumcount() + 1
    size = frame.groupby("period")["score"].transform("size")
    return (place.reindex(frame.index) / size).to_numpy()


def capture(y: np.ndarray, score: np.ndarray, period: np.ndarray, limit: float) -> float:
    """Share of all subscribers found when each month's list is called down to `limit`.

    People with equal scores have no order, so a cut-off inside a tied group takes the
    group's average response: the expected result of picking among them at random.
    """
    order = np.lexsort((-score, period))
    month, value, target = period[order], score[order], y[order]
    new_month = np.r_[True, month[1:] != month[:-1]]
    new_tie = new_month | np.r_[True, value[1:] != value[:-1]]
    tie_start = np.flatnonzero(new_tie)
    size = np.diff(np.r_[tie_start, len(y)])
    found = np.add.reduceat(target, tie_start)
    month_start = np.flatnonzero(new_month)
    month_id = np.cumsum(new_month)[tie_start] - 1
    calls = limit * np.diff(np.r_[month_start, len(y)])[month_id]
    already_called = tie_start - month_start[month_id]
    return (found * np.clip((calls - already_called) / size, 0, 1)).sum() / y.sum()


def best_f1_threshold(y: np.ndarray, score: np.ndarray) -> float:
    precision, recall, thresholds = precision_recall_curve(y, score)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
    return float(thresholds[np.argmax(f1[:-1])])


def summarize(y: np.ndarray, score: np.ndarray, period: np.ndarray, threshold: float) -> dict:
    chosen = (score >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, chosen, labels=[0, 1]).ravel()
    return {
        "same_month_auc": same_month_auc(y, score, period),
        "roc_auc": roc_auc_score(y, score),
        "pr_auc": average_precision_score(y, score),
        "brier": brier_score_loss(y, score),
        "actual_rate": y.mean(),
        "mean_predicted": score.mean(),
        "threshold": threshold,
        "share_selected": chosen.mean(),
        "precision": precision_score(y, chosen, zero_division=0),
        "recall": recall_score(y, chosen, zero_division=0),
        "f1": f1_score(y, chosen, zero_division=0),
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        **{f"capture_top_{int(k * 100)}": capture(y, score, period, k) for k in (0.1, 0.2, 0.3, 0.5)},
    }


def gains_table(y: np.ndarray, score: np.ndarray, period: np.ndarray,
                steps: int = 10) -> pd.DataFrame:
    """What calling further down each month's list brings. Step 1 is called first.

    Counts are expected values, so they can be fractions when scores are tied.
    """
    called = np.arange(1, steps + 1) / steps
    recall = np.array([capture(y, score, period, k) for k in called])
    found = np.diff(np.r_[0, recall]) * y.sum()
    return pd.DataFrame({
        "step": np.arange(1, steps + 1), "share_called": called,
        "contacts": len(y) / steps, "subscribers": found,
        "response_rate": found / (len(y) / steps),
        "lift": np.diff(np.r_[0, recall]) * steps,
        "cumulative_contacts": called * len(y),
        "cumulative_subscribers": recall * y.sum(),
        "recall": recall, "precision": recall * y.sum() / (called * len(y)),
        "cumulative_lift": recall / called})


def calibration_table(y: np.ndarray, score: np.ndarray, bins: int = 10) -> pd.DataFrame:
    """Predicted against actual response in equal-sized groups of similar scores."""
    group = np.ceil(np.round((1 - rank_share(score)) * bins, 9)).clip(1, bins).astype(int)
    frame = pd.DataFrame({"bin": group, "y": y, "score": score})
    return frame.groupby("bin").agg(
        contacts=("y", "size"), mean_predicted=("score", "mean"),
        actual_rate=("y", "mean")).reset_index()


def _compare(y: np.ndarray, scores: dict[str, np.ndarray], period: np.ndarray) -> dict:
    """Each score's ranking quality, and every gap to the last score given."""
    result = {}
    for name, score in scores.items():
        result[name, "same_month_auc"] = same_month_auc(y, score, period)
        for k in (0.2, 0.3, 0.5):
            result[name, f"capture_top_{int(k * 100)}"] = capture(y, score, period, k)
    *others, reference = scores
    for name in others:
        for metric in [m for n, m in list(result) if n == reference]:
            result[f"{name} minus {reference}", metric] = (
                result[name, metric] - result[reference, metric])
    return result


def _one_draw(number: int, y: np.ndarray, scores: dict, period: np.ndarray,
              day: np.ndarray) -> dict:
    rows = resample_days(day, period, np.random.default_rng([SEED, number]))
    return _compare(y[rows], {n: s[rows] for n, s in scores.items()}, period[rows])


def compare_scores(y: np.ndarray, scores: dict[str, np.ndarray], period: np.ndarray,
                   day: np.ndarray, rounds: int = 500, workers: int = 4) -> pd.DataFrame:
    """Estimates with 95% bootstrap intervals; the last score is the reference.

    Whole calling days are redrawn, because people called on one day are not independent.
    Each round has its own seed, so the result does not depend on the number of workers.
    """
    draws = Parallel(n_jobs=workers)(
        delayed(_one_draw)(number, y, scores, period, day) for number in range(rounds))
    limits = pd.DataFrame(draws).quantile([0.025, 0.975])
    return pd.DataFrame([
        {"score": name, "metric": metric, "estimate": estimate,
         "ci_low": limits[name, metric].iloc[0], "ci_high": limits[name, metric].iloc[1]}
        for (name, metric), estimate in _compare(y, scores, period).items()])
