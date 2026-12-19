"""Check the effect-size and interval calculations against hand formulas."""

import numpy as np
import pandas as pd
import pytest

from analysis.eda import associations, excess_phi2, group_differences
from analysis.significance import load_contacts


@pytest.fixture(scope="module")
def contacts() -> pd.DataFrame:
    return load_contacts()


def test_chi_square_by_hand():
    """Artificial 2x2 table: 30 of 40 against 10 of 40, so chi-square = 20."""
    trait = pd.Series(["a"] * 40 + ["b"] * 40)
    yes = pd.Series([1] * 30 + [0] * 10 + [1] * 10 + [0] * 30)
    chi2, dof, _, phi2 = excess_phi2(trait, yes)
    assert chi2 == pytest.approx(20) and dof == 1
    assert phi2 == pytest.approx(19 / 80)


def test_wilson_intervals_match_the_formula(contacts):
    z = 1.959964
    for row in group_differences(contacts).itertuples():
        n, p = row.contacts, row.response
        centre = (p + z**2 / (2 * n)) / (1 + z**2 / n)
        half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
        assert (row.ci_low, row.ci_high) == pytest.approx((centre - half, centre + half))


def test_timing_explains_most_of_the_previous_outcome_link(contacts):
    """The README relies on this drop."""
    row = associations(contacts).set_index("trait").loc["poutcome"]
    assert row["cramers_v"] > 2 * row["cramers_v_same_month"] > 0
