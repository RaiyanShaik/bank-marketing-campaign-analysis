"""Two follow-up questions about who to call, and how often.

  new_people_by_age.csv      do some ages respond better among people never contacted before?
  rule_with_age.csv          does adding age to the calling rule find more subscribers?
  repeat_calls.csv           is a repeat call to a past subscriber better than a new person?
  age_checks.csv             is the age effect really about channel, students or retired people?
  rule_effort.csv            does the rule save calls, or only move them?
  idea_test_plans.csv        people and months needed to test both ideas

Every comparison is made within the same month, with intervals that redraw whole calling
days. The age groups were chosen after looking at the data, so treat them as ideas to test.
Run with: make analyze
"""

import logging

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

from analysis.campaign_efficiency import LIST_SHARE, ROUNDS, WORKERS, month_odds_ratio
from analysis.significance import load_contacts
from config import ROOT
from features.calling_days import calling_day, resample_days
from features.model_features import load_model_data, split_by_time
from modeling.evaluation import SEED, capture, compare_scores
from modeling.train import rule_score

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("audience_insights")

AGE_GROUPS = {"under 35": (0, 34), "60 and over": (60, 120)}


def call_table(frame: pd.DataFrame) -> pd.DataFrame:
    """One row per call. A yes is counted on the last call made to that person."""
    calls = frame.loc[frame.index.repeat(frame["campaign"])].copy()
    calls["call_number"] = calls.groupby("contact_id").cumcount() + 1
    calls["said_yes"] = np.where(
        calls["call_number"] == calls["campaign"], calls["subscribed"], 0)
    return calls


def same_month(frame: pd.DataFrame, yes: str, first: np.ndarray, second: np.ndarray) -> dict:
    """Same-month odds ratio of first against second, redrawing whole calling days."""
    y, day = frame[yes].to_numpy(), frame["calling_day"].to_numpy()
    period = frame["period"].to_numpy()
    month, names = pd.factorize(period)

    def ratio(rows) -> float:
        return month_odds_ratio(y[rows], first[rows], second[rows], month[rows], len(names))

    draws = Parallel(n_jobs=WORKERS, prefer="threads")(
        delayed(lambda i: ratio(resample_days(day, period, np.random.default_rng([SEED, i]))))(i)
        for i in range(ROUNDS))
    low, high = np.percentile(draws, [2.5, 97.5])
    return {
        "count": int(first.sum()), "yes": int(y[first].sum()), "rate": y[first].mean(),
        "other_count": int(second.sum()), "other_rate": y[second].mean(),
        "month_odds_ratio": ratio(slice(None)), "ci_low": low, "ci_high": high}


def new_people_by_age(frame: pd.DataFrame) -> pd.DataFrame:
    new = frame[frame["poutcome"] == "nonexistent"]
    late = new["period"] >= "2009"
    rows = []
    for years, part in (("2008", new[~late]), ("2009-2010", new[late]), ("all", new)):
        age = part["age"].to_numpy()
        middle = (age >= 35) & (age <= 59)
        for label, (low, high) in AGE_GROUPS.items():
            rows.append({"years": years, "age": label, "compared_with": "35 to 59",
                         **same_month(part, "subscribed", (age >= low) & (age <= high), middle)})
    return pd.DataFrame(rows)


def rule_with_age(frame: pd.DataFrame) -> np.ndarray:
    """The calling rule, with under-35s and over-60s first among new people on one channel."""
    preferred = (frame["age"] < 35) | (frame["age"] >= 60)
    bonus = preferred & (frame["poutcome"] == "nonexistent")
    return rule_score(frame) + 0.1 * bonus.to_numpy()  # less than one step of the rule


def repeat_calls(frame: pd.DataFrame) -> pd.DataFrame:
    """2009-2010 only: past subscribers barely existed in 2008."""
    calls = call_table(frame[frame["period"] >= "2009"])
    past = (calls["poutcome"] == "success").to_numpy()
    new = (calls["poutcome"] == "nonexistent").to_numpy()
    number = calls["call_number"].to_numpy()
    second_third = (number == 2) | (number == 3)
    rows = []
    for label, first, second in (
        ("Past subscriber, call 1 vs new person, call 1", past & (number == 1), new & (number == 1)),
        ("Past subscriber, calls 2-3 vs new person, call 1", past & second_third, new & (number == 1)),
        ("Past subscriber, calls 4+ vs new person, call 1", past & (number >= 4), new & (number == 1)),
        ("Past subscriber, calls 2-3 vs own call 1", past & second_third, past & (number == 1)),
        ("Past subscriber, calls 4+ vs own call 1", past & (number >= 4), past & (number == 1)),
    ):
        rows.append({"comparison": label, **same_month(calls, "said_yes", first, second)})
    return pd.DataFrame(rows)


def age_checks(frame: pd.DataFrame) -> pd.DataFrame:
    """Repeat the age comparison within month and channel, then without students and retired."""
    new = frame[frame["poutcome"] == "nonexistent"].copy()
    # same_month groups by period, so a month-and-channel label compares within both.
    new["period"] = new["period"] + " " + new["contact"]
    new = new.sort_values(["period", "contact_id"])
    new["calling_day"] = new.groupby(["period", "calling_day"], sort=False).ngroup()
    rows = []
    for check, part in (
        ("same month and channel", new),
        ("also without students and retired", new[~new["job"].isin(["student", "retired"])]),
    ):
        age = part["age"].to_numpy()
        middle = (age >= 35) & (age <= 59)
        for label, (low, high) in AGE_GROUPS.items():
            rows.append({"check": check, "age": label, "compared_with": "35 to 59",
                         **same_month(part, "subscribed", (age >= low) & (age <= high), middle)})
    return pd.DataFrame(rows)


def rule_effort(test: pd.DataFrame) -> pd.DataFrame:
    """Share of calls, not only of people, used by the first part of each month's list."""
    y, calls = test["subscribed"].to_numpy(), test["campaign"].to_numpy()
    period = test["period"].to_numpy()
    rows = []
    for name, score in (("random", np.zeros(len(test))), ("simple_rule", rule_score(test)),
                        ("rule_with_age", rule_with_age(test))):
        for share in (0.2, 0.3, 0.5):
            used, found = capture(calls, score, period, share), capture(y, score, period, share)
            rows.append({
                "order": name, "share_of_people": share, "share_of_calls": used,
                "share_of_subscribers": found,
                "calls_per_subscription": used * calls.sum() / (found * y.sum())})
    return pd.DataFrame(rows)


def people_per_group(base: float, other: float) -> int:
    """80% power, 5% two-sided."""
    effect = abs(proportion_effectsize(other, base))
    return int(np.ceil(NormalIndPower().solve_power(effect, power=0.8, alpha=0.05)))


def idea_test_plans(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for year in ("2009", "2010"):
        part = frame[frame["period"].str[:4] == year]
        y, period = part["subscribed"].to_numpy(), part["period"].to_numpy()
        plain, aged = (capture(y, score, period, LIST_SHARE) / LIST_SHARE * y.mean()
                       for score in (rule_score(part), rule_with_age(part)))
        row = {"idea": f"add age to the rule, {year} conditions", "base": plain, "new": aged}
        if aged > plain:  # with no gain there is nothing to test
            called = people_per_group(plain, aged)
            monthly = len(part) / part["period"].nunique()
            row |= {"per_group": called, "months": 2 * called / LIST_SHARE / monthly}
        rows.append(row)
    # Stopping after one call keeps only first-call subscriptions. Up to three calls is what
    # the bank achieved, though it did not call everyone three times.
    past = frame[(frame["poutcome"] == "success") & (frame["period"] >= "2009")]
    won = past["subscribed"] == 1
    one, three = (won & (past["campaign"] == 1)).mean(), (won & (past["campaign"] <= 3)).mean()
    monthly = len(past) / past["period"].nunique()
    for label, rate in (("as observed", three), ("half the gain", one + (three - one) / 2)):
        called = people_per_group(one, rate)
        rows.append({"idea": f"past subscribers: up to 3 calls instead of 1, {label}",
                     "base": one, "new": rate, "per_group": called,
                     "months": 2 * called / monthly})
    return pd.DataFrame(rows)


def main() -> None:
    frame = load_contacts()
    frame["calling_day"] = calling_day(frame)
    _, test = split_by_time(load_model_data())
    comparison = compare_scores(
        test["subscribed"].to_numpy(),
        {"rule_with_age": rule_with_age(test), "simple_rule": rule_score(test)},
        test["period"].to_numpy(), test["calling_day"].to_numpy())
    for name, results in {
        "new_people_by_age": new_people_by_age(frame),
        "rule_with_age": comparison,
        "repeat_calls": repeat_calls(frame),
        "age_checks": age_checks(frame),
        "rule_effort": rule_effort(test),
        "idea_test_plans": idea_test_plans(frame),
    }.items():
        results.to_csv(ROOT / "docs/results" / f"{name}.csv", index=False, float_format="%.4g")
        log.info("saved docs/results/%s.csv (%d rows)", name, len(results))


if __name__ == "__main__":
    main()
