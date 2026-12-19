"""Profile every column and measure how strongly each trait goes with subscribing.

  data_profile.csv          one row per column: missing, unknown, distinct, range
  trait_associations.csv    chi-square and Cramer's V, overall and within the same month
  group_differences.csv     response with Wilson intervals and two-proportion z-tests

Cramer's V runs from 0 (no link) to 1. Response changed sharply over time, so the
same-month V shows what is left once timing is removed. Run with: make analyze
"""

import logging

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import (
    confint_proportions_2indep, proportion_confint, proportions_ztest,
)

from analysis.significance import COMPARISONS, load_contacts
from config import ROOT, get_engine

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("eda")

TRAITS = ["poutcome", "contact", "job", "age_band", "education", "marital",
          "credit_default", "housing", "loan", "day_of_week"]


def profile(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, column in frame.items():
        numeric = pd.api.types.is_numeric_dtype(column) and column.dtype != bool
        rows.append({
            "column": name, "missing": column.isna().sum(),
            "unknown": 0 if numeric else (column == "unknown").sum(),
            "distinct": column.nunique(),
            **({"min": column.min(), "median": column.median(), "mean": column.mean(),
                "max": column.max()} if numeric else {"most_common": column.mode()[0]})})
    return pd.DataFrame(rows)


def excess_phi2(trait: pd.Series, subscribed: pd.Series) -> tuple[float, int, float, float]:
    """Chi-square, degrees of freedom, p-value, and phi-squared less what chance alone adds."""
    table = pd.crosstab(trait, subscribed)
    if min(table.shape) < 2:
        return 0.0, 0, 1.0, 0.0
    chi2, p_value, dof, _ = chi2_contingency(table, correction=False)
    return chi2, dof, p_value, (chi2 - dof) / len(trait)


def associations(frame: pd.DataFrame) -> pd.DataFrame:
    """Cramer's V. The outcome has two values, so V is the square root of phi-squared."""
    rows = []
    for trait in TRAITS:
        chi2, dof, p_value, phi2 = excess_phi2(frame[trait], frame["subscribed"])
        months = [
            (len(m), excess_phi2(m[trait], m["subscribed"])[3])
            for _, m in frame.groupby("period")]
        same_month = sum(n * phi for n, phi in months) / len(frame)
        rows.append({
            "trait": trait, "chi2": chi2, "dof": dof, "p_value": p_value,
            "cramers_v": np.sqrt(max(phi2, 0)),
            "cramers_v_same_month": np.sqrt(max(same_month, 0))})
    result = pd.DataFrame(rows)
    result["p_holm"] = multipletests(result["p_value"], method="holm")[1]
    return result.sort_values("cramers_v_same_month", ascending=False)


def group_differences(frame: pd.DataFrame) -> pd.DataFrame:
    """Overall gaps in response. They mix the group's behaviour with timing."""
    rows = []
    for label, column, group, other in COMPARISONS:
        first = frame.loc[frame[column] == group, "subscribed"]
        second = frame.loc[
            frame[column] != group if other is None else frame[column] == other, "subscribed"]
        yes, size = [first.sum(), second.sum()], [len(first), len(second)]
        z, p_value = proportions_ztest(yes, size)
        low, high = proportion_confint(yes[0], size[0], method="wilson")
        other_low, other_high = proportion_confint(yes[1], size[1], method="wilson")
        gap_low, gap_high = confint_proportions_2indep(
            yes[0], size[0], yes[1], size[1], method="newcomb")
        rows.append({
            "comparison": label, "contacts": size[0], "response": first.mean(),
            "ci_low": low, "ci_high": high, "other_contacts": size[1],
            "other_response": second.mean(), "other_ci_low": other_low,
            "other_ci_high": other_high, "difference": first.mean() - second.mean(),
            "difference_ci_low": gap_low, "difference_ci_high": gap_high,
            "z": z, "p_value": p_value})
    result = pd.DataFrame(rows)
    result["p_holm"] = multipletests(result["p_value"], method="holm")[1]
    return result


def main() -> None:
    contacts = load_contacts()
    staging = pd.read_sql(
        "SELECT * FROM staging.stg_bank_marketing ORDER BY contact_id", get_engine())
    for name, results in {
        "data_profile": profile(staging),
        "trait_associations": associations(contacts),
        "group_differences": group_differences(contacts),
    }.items():
        results.to_csv(ROOT / "docs/results" / f"{name}.csv", index=False, float_format="%.4g")
        log.info("saved docs/results/%s.csv (%d rows)", name, len(results))


if __name__ == "__main__":
    main()
