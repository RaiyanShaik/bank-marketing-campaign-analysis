"""Re-test the project's own conclusions, and save what each one rests on.

  rule_by_evidence.csv    does the rule still win using only what earlier records support?
  rule_support.csv        was each part of the rule already clear before 2010?
  age_by_year.csv         does the under-35 advantage hold in every year?
  fair_comparison.csv     rule against model in 2010, both using records up to the end of 2009
  without_recent.csv      does the rule still beat random order without recent subscribers?
  recent_contact.csv      is "past subscriber" about the earlier yes, or about recent contact?

docs/EVIDENCE_REVIEW.md grades every finding and recommendation. The SQL side is
sql/analysis/12_evidence_review.sql. Run with: make model.
"""

import ast
import logging

import numpy as np
import pandas as pd

from analysis.audience_insights import same_month
from analysis.significance import load_contacts
from config import ROOT, get_engine
from features.calling_days import calling_day
from features.model_features import FEATURE_SETS, load_model_data, split_by_time
from modeling.evaluation import compare_scores
from modeling.select_model import choose, fit_predict
from modeling.train import rule_score

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("evidence_review")
OUTPUT = ROOT / "docs/evidence"


def rule_without_hindsight(frame: pd.DataFrame) -> np.ndarray:
    """Only the two parts that the training records support on their own."""
    return ((frame["contact"] == "cellular") - 2.0 * (frame["poutcome"] == "failure")).to_numpy()


def rule_by_evidence(frame: pd.DataFrame) -> pd.DataFrame:
    """Each version of the rule against the model, on the whole test period and on 2010 alone."""
    scores = pd.read_sql("SELECT contact_id, score FROM analytics.model_scores", get_engine())
    test = frame.merge(scores, on="contact_id", validate="one_to_one").sort_values("contact_id")
    rows = []
    for period, part in (("test period", test), ("2010 only", test[test["period"] >= "2010"])):
        for name, score in (("full rule", rule_score(part)),
                            ("rule without hindsight", rule_without_hindsight(part))):
            result = compare_scores(
                part["subscribed"].to_numpy(), {name: score, "model": part["score"].to_numpy()},
                part["period"].to_numpy(), part["calling_day"].to_numpy())
            rows.append(result.assign(records=period))
    table = pd.concat(rows).drop_duplicates(["records", "score", "metric"])
    return table[["records", "score", "metric", "estimate", "ci_low", "ci_high"]]


def fair_comparison(_: pd.DataFrame) -> pd.DataFrame:
    """The chosen model retrained once on 2008-2009, then compared with the rule on 2010.

    The stored model stopped learning in April 2009, while the rule's support runs to the end
    of 2009. Comparing those two on 2010 would flatter the rule.
    """
    records = load_model_data()
    chosen = choose(pd.read_csv(ROOT / "docs/model/selection.csv"))
    before, later = records[records["period"] < "2010"], records[records["period"] >= "2010"]
    model = fit_predict(chosen["model"], FEATURE_SETS[chosen["features"]],
                        ast.literal_eval(chosen["settings"]), before, later)
    return compare_scores(
        later["subscribed"].to_numpy(), {"rule": rule_score(later), "model to 2009": model},
        later["period"].to_numpy(), later["calling_day"].to_numpy())


def without_recent(_: pd.DataFrame) -> pd.DataFrame:
    """The rule on the test period with every recent subscriber taken off the lists."""
    test = split_by_time(load_model_data())[1]
    rest = test[test["poutcome"] != "success"]
    table = compare_scores(
        rest["subscribed"].to_numpy(),
        {"rule": rule_score(rest), "random order": np.zeros(len(rest))},
        rest["period"].to_numpy(), rest["calling_day"].to_numpy())
    return table[table["metric"] == "capture_top_30"]


def compare_groups(frame: pd.DataFrame, groups: dict) -> pd.DataFrame:
    return pd.DataFrame([
        {"comparison": name, "records": label, **same_month(
            part, "subscribed", first(part).to_numpy(), second(part).to_numpy())}
        for name, (label, part, first, second) in groups.items()])


def rule_support(frame: pd.DataFrame) -> pd.DataFrame:
    before = frame[frame["period"] < "2010"]
    new = lambda d: d["poutcome"] == "nonexistent"
    return compare_groups(before, {
        "past subscribers vs new": ("2008-2009", before, lambda d: d["poutcome"] == "success", new),
        "past refusals vs new": ("2008-2009", before, lambda d: d["poutcome"] == "failure", new),
        "mobile vs landline": ("2008-2009", before, lambda d: d["contact"] == "cellular",
                               lambda d: d["contact"] == "telephone")})


def age_by_year(frame: pd.DataFrame) -> pd.DataFrame:
    new = frame[frame["poutcome"] == "nonexistent"]
    return compare_groups(new, {
        f"under 35 vs 35 to 59, {year}": (
            "new people", new[new["period"].str[:4] == year], lambda d: d["age"] < 35,
            lambda d: d["age"].between(35, 59)) for year in ("2008", "2009", "2010")})


def recent_contact(frame: pd.DataFrame) -> pd.DataFrame:
    """Days since the last contact are known for every past subscriber but few past refusals."""
    late = frame[frame["period"] >= "2009"]
    recent_refusal = lambda d: (d["poutcome"] == "failure") & d["pdays"].notna()
    return compare_groups(late, {
        "recent refusals vs new": ("2009-2010", late, recent_refusal,
                                   lambda d: d["poutcome"] == "nonexistent"),
        "past subscribers vs recent refusals": (
            "2009-2010", late, lambda d: d["poutcome"] == "success", recent_refusal)})


def main() -> None:
    days = pd.read_sql("SELECT contact_id, pdays FROM analytics.fct_campaign_contacts", get_engine())
    frame = load_contacts().merge(days, on="contact_id", validate="one_to_one")
    frame["calling_day"] = calling_day(frame)
    OUTPUT.mkdir(exist_ok=True)
    for build in (rule_by_evidence, fair_comparison, without_recent, rule_support, age_by_year, recent_contact):
        table = build(frame)
        table.to_csv(OUTPUT / f"{build.__name__}.csv", index=False, float_format="%.4g")
        log.info("saved docs/evidence/%s.csv (%d rows)", build.__name__, len(table))


if __name__ == "__main__":
    main()
