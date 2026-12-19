"""Choose the model, inputs, settings and threshold from the training rows only.

Each candidate is trained on earlier months and checked on the months that follow, four
times. The final test rows are never read here.
"""

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from features.model_features import FEATURE_SETS, make_preprocessor
from modeling.evaluation import SEED, best_f1_threshold, same_month_auc

WORKERS = 4  # parallel fits; each candidate is independent, so results do not change

# Boosting must beat the logistic baseline by this much same-month AUC to be worth its
# extra complexity. Fixed before the test rows were scored.
MIN_GAIN = 0.01

# Months to check on; everything before them is used to train.
FOLDS = [["2008-07"], ["2008-08"], ["2008-10", "2008-11", "2008-12"], ["2009-03", "2009-04"]]

SETTINGS = {
    "logistic": [{"alpha": a} for a in (1, 10, 100)],
    "boosting": [
        {"max_leaf_nodes": leaves, "max_iter": trees}
        for leaves in (4, 8, 16) for trees in (100, 300)],
}


def make_model(kind: str, columns: list[str], settings: dict) -> Pipeline:
    if kind == "logistic":
        model = LogisticRegression(max_iter=2000, **settings)
    else:
        # early_stopping is off because it would hold out random rows, ignoring time.
        model = HistGradientBoostingClassifier(
            learning_rate=0.05, min_samples_leaf=50, early_stopping=False,
            random_state=SEED, **settings)
    return Pipeline([
        ("prepare", make_preprocessor(columns, scale=kind == "logistic")), ("model", model)])


def fit_predict(kind: str, columns: list[str], settings: dict,
                train: pd.DataFrame, check: pd.DataFrame) -> np.ndarray:
    model = make_model(kind, columns, settings).fit(train[columns], train["subscribed"])
    return model.predict_proba(check[columns])[:, 1]


def check_candidate(kind: str, columns: list[str], settings: dict,
                    train: pd.DataFrame) -> dict:
    fold_auc, scores, targets = [], [], []
    for months in FOLDS:
        earlier = train[train["period"] < months[0]]
        check = train[train["period"].isin(months)]
        score = fit_predict(kind, columns, settings, earlier, check)
        y = check["subscribed"].to_numpy()
        fold_auc.append(same_month_auc(y, score, check["period"].to_numpy()))
        scores.append(score)
        targets.append(y)
    return {
        "mean_same_month_auc": float(np.mean(fold_auc)),
        **{f"auc_fold_{i}": auc for i, auc in enumerate(fold_auc, start=1)},
        "threshold": best_f1_threshold(np.concatenate(targets), np.concatenate(scores)),
    }


def select(train: pd.DataFrame) -> pd.DataFrame:
    """Every candidate, best first."""
    candidates = [
        (kind, name, settings) for name in FEATURE_SETS
        for kind, options in SETTINGS.items() for settings in options]
    checks = Parallel(n_jobs=WORKERS)(
        delayed(check_candidate)(kind, FEATURE_SETS[name], settings, train)
        for kind, name, settings in candidates)
    rows = [
        {"model": kind, "features": name, "settings": settings, **check}
        for (kind, name, settings), check in zip(candidates, checks)]
    return pd.DataFrame(rows).sort_values(
        "mean_same_month_auc", ascending=False, ignore_index=True)


def choose(selection: pd.DataFrame) -> pd.Series:
    """Best logistic model, unless boosting beats it by at least MIN_GAIN."""
    best = {kind: rows.iloc[0] for kind, rows in selection.groupby("model")}
    gain = best["boosting"]["mean_same_month_auc"] - best["logistic"]["mean_same_month_auc"]
    return best["boosting"] if gain >= MIN_GAIN else best["logistic"]
