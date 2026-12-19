"""Train, test and save the response models, then write test-period scores to PostgreSQL.

Order matters: the model is chosen on training rows first, and only then are test rows scored.
Run with: make model
"""

import logging

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.inspection import permutation_importance

from analysis.significance import COMPARISONS, compare, load_contacts
from config import ROOT, get_engine
from features.model_features import (
    FEATURE_SETS, SENSITIVITY_SETS, load_model_data, split_by_time,
)
from modeling.evaluation import (
    SEED, calibration_table, compare_scores, gains_table, rank_share, same_month_auc, summarize,
)
from modeling.select_model import (
    SETTINGS, WORKERS, check_candidate, choose, fit_predict, make_model, select,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("train")

MIN_MONTH_CONTACTS = 100


def rule_score(frame: pd.DataFrame) -> np.ndarray:
    """Day 2's advice without a model: past subscribers first, past refusals last, and
    cellular before telephone among equals. Scaled to 0-1; it is an order, not a probability.
    """
    history = frame["poutcome"].map({"success": 2, "nonexistent": 1, "failure": 0})
    return ((2 * history + (frame["contact"] == "cellular")) / 5).to_numpy()


def best_settings(selection: pd.DataFrame, kind: str, features: str) -> pd.Series:
    rows = selection[(selection["model"] == kind) & (selection["features"] == features)]
    return rows.iloc[0]


def run_variant(kind: str, columns: list[str], settings: dict, threshold: float | None,
                train: pd.DataFrame, test: pd.DataFrame) -> tuple[np.ndarray, float]:
    if threshold is None:  # sensitivity runs have not been through selection
        threshold = check_candidate(kind, columns, settings, train)["threshold"]
    return fit_predict(kind, columns, settings, train, test), threshold


def rolling_month(kind: str, columns: list[str], settings: dict,
                  frame: pd.DataFrame, month: str) -> np.ndarray:
    """Retrain on everything before this month, then score it."""
    return fit_predict(kind, columns, settings, frame[frame["period"] < month],
                       frame[frame["period"] == month])


def save(frame: pd.DataFrame, name: str) -> None:
    frame.to_csv(ROOT / "docs/model" / f"{name}.csv", index=False, float_format="%.4g")
    log.info("saved docs/model/%s.csv (%d rows)", name, len(frame))


def write_scores(scores: pd.DataFrame) -> None:
    with get_engine().begin() as connection:
        connection.exec_driver_sql((ROOT / "sql/schema/02_model_scores.sql").read_text())
        scores.to_sql("model_scores", connection, schema="analytics", if_exists="append",
                      index=False, method="multi", chunksize=2000)


def main() -> None:
    (ROOT / "docs/model").mkdir(exist_ok=True)
    frame = load_model_data()
    train, test = split_by_time(frame)
    contacts = load_contacts()
    y, period = test["subscribed"].to_numpy(), test["period"].to_numpy()

    # 1. Choose, using training rows only.
    selection = select(train)
    chosen = choose(selection)
    final = f"{chosen['model']}_{chosen['features']}"
    log.info("chosen on training rows: %s %s", final, chosen["settings"])
    save(selection, "selection")

    # 2. Score the test rows once with every variant.
    variants = {}
    for kind in SETTINGS:
        for name, columns in FEATURE_SETS.items():
            best = best_settings(selection, kind, name)
            variants[f"{kind}_{name}"] = (kind, columns, best["settings"], best["threshold"])
            variants[f"{kind}_{name}_plus_campaign"] = (
                kind, SENSITIVITY_SETS[f"{name}_plus_campaign"], best["settings"], None)
    fitted = Parallel(n_jobs=WORKERS)(
        delayed(run_variant)(*spec, train, test) for spec in variants.values())
    results = dict(zip(variants, fitted))
    scores = {name: score for name, (score, _) in results.items()}
    scores["simple_rule"] = rule_score(test)
    metrics = pd.DataFrame([
        {"variant": name, "chosen": name == final,
         "usable_before_call": "campaign" not in name,
         **summarize(y, score, period, threshold)}
        for name, (score, threshold) in results.items()])
    save(metrics, "test_metrics")

    # 3. Who to call first: the model against the simple rule, month by month.
    pair = {name: scores[name] for name in (final, "simple_rule")}
    for name, steps in (("deciles", 10), ("tradeoff", 20)):
        save(pd.concat([gains_table(y, score, period, steps).assign(score=label)
                        for label, score in pair.items()]), name)
    save(calibration_table(y, scores[final]), "calibration")
    save(compare_scores(y, pair, period, test["calling_day"].to_numpy()), "model_vs_rule")
    # The rule came from Day 2, which looked at every year. Check it on training rows alone.
    train_rule = []
    for label, column, group, other in COMPARISONS[:3]:
        train_rule.append({"comparison": label, **compare(
            contacts[contacts["contact_id"] < test["contact_id"].iloc[0]],
            column, group, other)})
    save(pd.DataFrame(train_rule), "rule_on_training_rows")

    # 4. Drift: the frozen model against one retrained before every month.
    sizes = frame["period"].value_counts()
    months = [m for m in sorted(frame["period"].unique())
              if m >= "2008-11" and sizes[m] >= MIN_MONTH_CONTACTS]
    columns = FEATURE_SETS[chosen["features"]]
    jobs = [(kind, month) for kind in SETTINGS for month in months]
    retrained = dict(zip(jobs, Parallel(n_jobs=WORKERS)(
        delayed(rolling_month)(
            kind, columns, best_settings(selection, kind, chosen["features"])["settings"],
            frame, month) for kind, month in jobs)))
    rolling = []
    for kind, month in jobs:
        rows = frame[frame["period"] == month]
        target, label = rows["subscribed"].to_numpy(), rows["period"].to_numpy()
        row = {"period": month, "model": kind, "contacts": len(rows),
               "actual_rate": target.mean(),
               "rule_auc": same_month_auc(target, rule_score(rows), label),
               "retrained_auc": same_month_auc(target, retrained[kind, month], label),
               "retrained_mean_predicted": retrained[kind, month].mean()}
        # April 2009 is split between training and test, so the frozen model starts in May.
        if month > period[0]:
            frozen = scores[f"{kind}_{chosen['features']}"][period == month]
            row |= {"frozen_auc": same_month_auc(target, frozen, label),
                    "frozen_mean_predicted": frozen.mean()}
        rolling.append(row)
    save(pd.DataFrame(rolling), "rolling_origin")

    later = [m for m in months if m > period[0]]
    for name, span in (("retrained_vs_rule", later),
                       ("retrained_vs_rule_2010", [m for m in later if m >= "2010"])):
        rows = frame[frame["period"].isin(span)]  # months are contiguous and in time order
        save(compare_scores(
            rows["subscribed"].to_numpy(),
            {**{f"{kind}_retrained": np.concatenate([retrained[kind, m] for m in span])
                for kind in SETTINGS},
             "simple_rule": rule_score(rows)},
            rows["period"].to_numpy(), rows["calling_day"].to_numpy()), name)

    # 5. Which inputs the chosen model relies on, measured on the test rows.
    model = make_model(chosen["model"], columns, chosen["settings"])
    model.fit(train[columns], train["subscribed"])

    def scorer(fitted_model, inputs, target):
        return same_month_auc(
            np.asarray(target), fitted_model.predict_proba(inputs)[:, 1], period)

    importance = permutation_importance(
        model, test[columns], y, scoring=scorer, n_repeats=5, random_state=SEED,
        n_jobs=WORKERS)
    save(pd.DataFrame({
        "feature": columns, "auc_drop": importance.importances_mean,
        "sd": importance.importances_std,
    }).sort_values("auc_drop", ascending=False), "importance")

    # 6. Test-period scores for SQL and Tableau.
    shares = {name: rank_share(score, period) for name, score in pair.items()}
    write_scores(pd.DataFrame({
        "contact_id": test["contact_id"].to_numpy(), "model_name": final,
        "score": scores[final],
        "month_decile": np.ceil(np.round(shares[final] * 10, 9)).astype(int),
        "rule_decile": np.ceil(np.round(shares["simple_rule"] * 10, 9)).astype(int),
        "above_threshold": scores[final] >= chosen["threshold"]}))
    log.info("wrote %s rows to analytics.model_scores", f"{len(test):,}")


if __name__ == "__main__":
    main()
