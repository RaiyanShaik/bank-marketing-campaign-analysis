"""Are the findings robust to calling day, does volume matter, and how would we test the rule?

  calling_day_check.csv   same-month odds ratios with intervals based on whole calling days
  weekday_check.csv       weekday effects before and after grouping by calling day
  daily_volume.csv        response on busier days, with checks on how records are dated
  rule_test_plan.csv      people needed to test the calling rule against random order

Run with: make analyze
"""

import logging

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from joblib import Parallel, delayed
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

from analysis.significance import COMPARISONS, FORMULA, compare, load_contacts
from config import ROOT
from features.calling_days import calling_day, resample_days
from modeling.evaluation import SEED, capture
from modeling.train import rule_score

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("campaign_efficiency")

ROUNDS = 400
WORKERS = 4
LIST_SHARE = 0.30  # each arm calls the first 30% of its list
PROFILE = " + C(period) + C(poutcome) + C(contact) + C(age_band) + C(job)"


def pair_masks(frame: pd.DataFrame, column: str, group: str, other: str | None):
    first = (frame[column] == group).to_numpy()
    return first, ~first if other is None else (frame[column] == other).to_numpy()


def month_odds_ratio(y, first, second, month, months) -> float:
    """Mantel-Haenszel odds ratio: sum(ad/n) / sum(bc/n) over months."""
    a, b, c, d = (np.bincount(month, weights=w, minlength=months)
                  for w in (first * y, first * (1 - y), second * y, second * (1 - y)))
    n = np.maximum(a + b + c + d, 1)
    return (a * d / n).sum() / (b * c / n).sum()


def check_calling_days(frame: pd.DataFrame) -> pd.DataFrame:
    """Day 2's comparisons again, redrawing whole days instead of single people."""
    y, day = frame["subscribed"].to_numpy(), frame["calling_day"].to_numpy()
    period = frame["period"].to_numpy()
    month, names = pd.factorize(period)
    masks = [pair_masks(frame, *spec) for _, *spec in COMPARISONS]

    def draw(number: int) -> list[float]:
        rows = resample_days(day, period, np.random.default_rng([SEED, number]))
        return [month_odds_ratio(y[rows], a[rows], b[rows], month[rows], len(names))
                for a, b in masks]

    draws = Parallel(n_jobs=WORKERS, prefer="threads")(delayed(draw)(i) for i in range(ROUNDS))
    low, high = np.percentile(draws, [2.5, 97.5], axis=0)
    rows = []
    for i, (label, *spec) in enumerate(COMPARISONS):
        person = compare(frame, *spec)
        rows.append({
            "comparison": label, "month_odds_ratio": person["month_odds_ratio"],
            "person_ci_low": person["ci_low"], "person_ci_high": person["ci_high"],
            "day_ci_low": low[i], "day_ci_high": high[i],
            "still_clear": bool(low[i] > 1 or high[i] < 1)})
    return pd.DataFrame(rows)


def check_weekdays(frame: pd.DataFrame) -> pd.DataFrame:
    data = frame[frame["credit_default"] != "yes"]
    rows = []
    for method, options in {
        "people independent": {"cov_type": "HC1"},
        "grouped by calling day": {
            "cov_type": "cluster", "cov_kwds": {"groups": data["calling_day"]}},
    }.items():
        fit = smf.logit(FORMULA, data).fit(disp=0, maxiter=200, **options)
        limits = fit.conf_int()
        for name in fit.params.index[fit.params.index.str.contains("day_of_week")]:
            rows.append({
                "method": method, "weekday": name[-4:-1], "compared_with": "fri",
                "odds_ratio": np.exp(fit.params[name]), "ci_low": np.exp(limits.loc[name, 0]),
                "ci_high": np.exp(limits.loc[name, 1]), "p_value": fit.pvalues[name]})
    return pd.DataFrame(rows)


def daily_volume(frame: pd.DataFrame) -> pd.DataFrame:
    """Odds of a yes when a day's records double, for similar people in the same month."""
    size = frame.groupby("calling_day")["subscribed"].transform("size")
    data = frame.assign(log2_size=np.log2(size), size=size)
    year = data["period"].str[:4]
    # Records are dated by the last call. If quiet closing-off of long chases made busy days
    # look bad, the link would vanish among people who were called only once.
    subsets = {
        "all": data, "2008": data[year == "2008"], "2009": data[year == "2009"],
        "2010": data[year == "2010"], "called once only": data[data["campaign"] == 1],
        "days with 10+ records": data[data["size"] >= 10]}
    rows = []
    for name, part in subsets.items():
        fit = smf.logit("subscribed ~ log2_size" + PROFILE, part).fit(
            disp=0, maxiter=200, cov_type="cluster", cov_kwds={"groups": part["calling_day"]})
        low, high = np.exp(fit.conf_int().loc["log2_size"])
        rows.append({
            "records_used": name, "records": len(part),
            "calling_days": part["calling_day"].nunique(),
            "odds_ratio_per_doubling": np.exp(fit.params["log2_size"]),
            "ci_low": low, "ci_high": high, "p_value": fit.pvalues["log2_size"]})
    return pd.DataFrame(rows)


def rule_test_plan(frame: pd.DataFrame) -> pd.DataFrame:
    """Split each month's list at random in two. One half is called in rule order, the other
    in random order, each until 30% has been called. Compare responses among those called.

    80% power, 5% two-sided. Half the observed gain is included because the rule was written
    after seeing this data, so its true gain may be smaller.
    """
    rows = []
    for year, part in frame.groupby(frame["period"].str[:4]):
        y = part["subscribed"].to_numpy()
        random_rate = y.mean()
        found = capture(y, rule_score(part), part["period"].to_numpy(), LIST_SHARE)
        gain = found / LIST_SHARE * random_rate - random_rate
        monthly = len(part) / part["period"].nunique()
        for label, share in (("as observed", 1.0), ("half as large", 0.5)):
            effect = proportion_effectsize(random_rate + share * gain, random_rate)
            called = int(np.ceil(NormalIndPower().solve_power(effect, power=0.8, alpha=0.05)))
            people = int(np.ceil(2 * called / LIST_SHARE))
            rows.append({
                "conditions_like": year, "gain_assumed": label, "random_response": random_rate,
                "rule_response": random_rate + share * gain, "called_per_arm": called,
                "list_needed": people, "records_per_month": monthly,
                "months_needed": people / monthly})
    return pd.DataFrame(rows)


def main() -> None:
    frame = load_contacts()
    frame["calling_day"] = calling_day(frame)
    for name, results in {
        "calling_day_check": check_calling_days(frame),
        "weekday_check": check_weekdays(frame),
        "daily_volume": daily_volume(frame),
        "rule_test_plan": rule_test_plan(frame),
    }.items():
        results.to_csv(ROOT / "docs/results" / f"{name}.csv", index=False, float_format="%.4g")
        log.info("saved docs/results/%s.csv (%d rows)", name, len(results))


if __name__ == "__main__":
    main()
