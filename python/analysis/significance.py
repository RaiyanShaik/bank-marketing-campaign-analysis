"""Test whether the SQL findings are real, large, and hold within the same month.

Response rates rose from 4.8% to 52.1% over the file, so a group contacted mostly in good
months looks good whatever its own behaviour. Each comparison is therefore made twice:
  raw    all months pooled
  month  within each month, then combined (Cochran-Mantel-Haenszel)

Results are associations. Contacts were not randomly assigned to groups or channels, and
repeat contacts with one person cannot be identified, so intervals may be too narrow.
Run with: make analyze
"""

import logging

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.contingency_tables import StratifiedTable
from statsmodels.stats.multitest import multipletests

from config import ROOT, get_engine

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("significance")

# label, column, group value, comparison value (None = everyone else)
COMPARISONS = [
    ("Previous subscribers vs never contacted", "poutcome", "success", "nonexistent"),
    ("Previous refusals vs never contacted", "poutcome", "failure", "nonexistent"),
    ("Cellular vs telephone", "contact", "cellular", "telephone"),
    ("11+ calls vs 1 call", "calls", "11+", "1"),
    ("Students vs other jobs", "job", "student", None),
    ("Retired vs other jobs", "job", "retired", None),
    ("Blue-collar vs other jobs", "job", "blue-collar", None),
    ("University degree vs other education", "education", "university.degree", None),
    ("Age 17-24 vs other ages", "age_band", "17-24", None),
    ("Age 65+ vs other ages", "age_band", "65+", None),
    ("Housing loan vs none", "housing", "yes", "no"),
    ("Personal loan vs none", "loan", "yes", "no"),
]

FORMULA = (
    "subscribed ~ C(period) + C(contact, Treatment('telephone'))"
    " + C(poutcome, Treatment('nonexistent')) + C(job, Treatment('admin.'))"
    " + C(age_band, Treatment('35-44')) + C(education, Treatment('high.school'))"
    " + C(marital, Treatment('married')) + C(credit_default, Treatment('no'))"
    " + C(day_of_week, Treatment('fri'))"
)


def load_contacts() -> pd.DataFrame:
    """One row per contact record, with its outcome."""
    frame = pd.read_sql(
        """SELECT c.contact_id, c.period_month::TEXT AS period, c.contact, c.poutcome, c.job, c.age, c.age_band,
                  c.education, c.marital, c.credit_default, c.housing, c.loan,
                  c.day_of_week, o.campaign, o.subscribed
           FROM analytics.fct_campaign_contacts AS c
           JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
           ORDER BY contact_id""",
        get_engine(),
    )
    frame["calls"] = np.select(
        [frame["campaign"] == 1, frame["campaign"] >= 11], ["1", "11+"], "2-10")
    return frame


def compare(frame: pd.DataFrame, column: str, group: str, other: str | None) -> dict:
    """Compare two groups overall and within the same month."""
    in_group = frame[column] == group
    in_other = ~in_group if other is None else frame[column] == other
    data = pd.DataFrame({
        "period": frame["period"], "group": in_group, "subscribed": frame["subscribed"],
    })[in_group | in_other]

    def table(rows: pd.DataFrame) -> np.ndarray:
        """Rows: group, other. Columns: subscribed, did not."""
        counts = pd.crosstab(rows["group"], rows["subscribed"])
        return counts.reindex(index=[True, False], columns=[1, 0], fill_value=0).to_numpy()

    pooled = table(data)
    by_month = [table(rows) for _, rows in data.groupby("period")]
    # Months with only one group, or only one outcome, carry no information.
    usable = [t for t in by_month if t.sum(axis=0).all() and t.sum(axis=1).all()]
    strata = StratifiedTable([t.astype(float) for t in usable])
    low, high = strata.oddsratio_pooled_confint()
    return {
        "group_records": int(pooled[0].sum()),
        "group_response_pct": 100 * pooled[0, 0] / pooled[0].sum(),
        "other_response_pct": 100 * pooled[1, 0] / pooled[1].sum(),
        "raw_odds_ratio": pooled[0, 0] * pooled[1, 1] / (pooled[0, 1] * pooled[1, 0]),
        "month_odds_ratio": strata.oddsratio_pooled,
        "ci_low": low,
        "ci_high": high,
        "p_value": strata.test_null_odds().pvalue,
        "months_used": len(usable),
    }


def run_comparisons(frame: pd.DataFrame) -> pd.DataFrame:
    """All comparisons, with Holm-adjusted p-values because we test several at once."""
    results = pd.DataFrame(
        [{"comparison": label, **compare(frame, *spec)} for label, *spec in COMPARISONS])
    results["p_holm"] = multipletests(results["p_value"], method="holm")[1]
    return results


def run_regression(frame: pd.DataFrame) -> pd.DataFrame:
    """Odds ratios for each trait with month and all the other traits held constant."""
    # Only 3 records have credit_default = yes and none subscribed, so no odds ratio exists.
    data = frame[frame["credit_default"] != "yes"]
    model = smf.logit(FORMULA, data).fit(disp=0, maxiter=200, cov_type="HC1")
    if not model.mle_retvals["converged"]:
        raise RuntimeError("Logistic regression did not converge")
    interval = model.conf_int()
    results = pd.DataFrame({
        "odds_ratio": np.exp(model.params),
        "ci_low": np.exp(interval[0]),
        "ci_high": np.exp(interval[1]),
        "p_value": model.pvalues,
    })
    results = results[~results.index.str.contains(r"Intercept|C\(period\)")]
    parts = results.index.str.extract(r"C\((\w+), Treatment\('(.+)'\)\)\[T\.(.+)\]")
    results.insert(0, "trait", parts[0].to_numpy())
    results.insert(1, "value", parts[2].to_numpy())
    results.insert(2, "compared_with", parts[1].to_numpy())
    return results.reset_index(drop=True)


def main() -> None:
    frame = load_contacts()
    for name, results in {
        "same_month_comparisons": run_comparisons(frame),
        "adjusted_odds_ratios": run_regression(frame),
    }.items():
        path = ROOT / "docs/results" / f"{name}.csv"
        results.to_csv(path, index=False, float_format="%.4g")
        log.info("saved %s (%d rows)", path.relative_to(ROOT), len(results))


if __name__ == "__main__":
    main()
