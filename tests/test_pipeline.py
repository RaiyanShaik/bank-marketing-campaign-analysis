"""Compare the database with numbers recomputed from the source file by pandas.

pandas is a second, independent route to each number, so a mistake in the SQL shows up
as a mismatch. Needs `make db-up load transform` first.
"""

import pandas as pd
import pytest

from config import COLUMN_MAP, EXPECTED_ROWS, RAW_CSV, get_engine

POST_CONTACT_COLUMNS = {"duration", "campaign", "subscribed", "y"}
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


@pytest.fixture(scope="session")
def source() -> pd.DataFrame:
    frame = pd.read_csv(RAW_CSV, sep=";", dtype=str, keep_default_na=False)
    frame = frame.rename(columns=COLUMN_MAP)
    frame.index = pd.RangeIndex(1, len(frame) + 1)
    return frame


@pytest.fixture(scope="session")
def query():
    engine = get_engine()
    yield lambda sql: pd.read_sql(sql, engine)
    engine.dispose()


@pytest.fixture(scope="session")
def staging(query) -> pd.DataFrame:
    return query("SELECT * FROM staging.stg_bank_marketing ORDER BY contact_id")


def test_raw_is_an_exact_copy_of_the_source(source, query):
    raw = query("SELECT * FROM raw.raw_bank_marketing ORDER BY source_row_number")
    assert len(raw) == EXPECTED_ROWS
    raw = raw.set_index("source_row_number")[list(source.columns)]
    assert (raw.to_numpy() == source.to_numpy()).all()


@pytest.mark.parametrize(
    "column",
    ["age", "duration", "campaign", "previous", "emp_var_rate",
     "cons_price_idx", "cons_conf_idx", "euribor3m", "nr_employed"],
)
def test_typing_changes_no_numbers(source, staging, column):
    expected = pd.to_numeric(source[column]).to_numpy()
    assert (staging[column].astype(float).to_numpy() == expected).all()


def test_inferred_years_split_the_file_correctly(source, staging):
    month = source["month"].map({name: i for i, name in enumerate(MONTHS, start=1)})
    year = 2008 + (month.diff() < 0).cumsum()
    assert (staging["contact_year"].to_numpy() == year.to_numpy()).all()
    assert staging["contact_year"].value_counts().to_dict() == {
        2008: 27690, 2009: 11440, 2010: 2058}


def test_pdays_999_becomes_null_and_conflicts_are_flagged(source, staging):
    is_999 = (source["pdays"] == "999").to_numpy()
    assert (staging["pdays"].isna().to_numpy() == is_999).all()
    conflict = is_999 & (source["previous"] != "0").to_numpy()
    assert (staging["is_pdays_inconsistent"].to_numpy() == conflict).all()


def test_duplicates_are_flagged_not_deleted(source, staging):
    expected = source.duplicated().to_numpy()
    assert (staging["is_duplicate"].to_numpy() == expected).all()


def test_contacts_and_outcomes_match_one_to_one(query):
    result = query(
        """SELECT COUNT(*) AS total, COUNT(c.contact_id) AS contacts,
                  COUNT(o.contact_id) AS outcomes
           FROM analytics.fct_campaign_contacts AS c
           FULL JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)"""
    ).iloc[0]
    assert set(result) == {EXPECTED_ROWS}


def test_no_post_contact_column_in_the_contacts_table(query):
    """Leakage guard: a model reading this table cannot see the outcome of the call."""
    columns = set(query("SELECT * FROM analytics.fct_campaign_contacts LIMIT 0").columns)
    assert columns and not columns & POST_CONTACT_COLUMNS


def test_campaign_mart_matches_the_source(source, staging, query):
    mart = query(
        "SELECT * FROM analytics.mart_campaign_performance ORDER BY period_month, contact")
    frame = pd.DataFrame({
        "period": staging["period_month"].to_numpy(),
        "contact": source["contact"].to_numpy(),
        "yes": (source["y"] == "yes").to_numpy(),
    })
    expected = frame.groupby(["period", "contact"])["yes"].agg(["size", "sum"])
    assert mart["contacts"].tolist() == expected["size"].tolist()
    assert mart["subscriptions"].tolist() == expected["sum"].tolist()


def test_segment_lift_matches_a_separate_calculation(source, staging, query):
    mart = query(
        "SELECT * FROM analytics.mart_customer_response WHERE segment_type = 'job'"
    ).set_index("segment_value")
    frame = pd.DataFrame({
        "job": source["job"].to_numpy(),
        "period": staging["period_month"].to_numpy(),
        "yes": (source["y"] == "yes").astype(int).to_numpy(),
    })
    frame["expected"] = frame.groupby("period")["yes"].transform("mean")
    groups = frame.groupby("job")
    lift = groups["yes"].mean() / frame["yes"].mean()
    adjusted = groups["yes"].sum() / groups["expected"].sum()
    assert set(mart.index) == set(lift.index)
    for job in mart.index:
        assert float(mart.loc[job, "lift"]) == pytest.approx(lift[job], abs=0.001)
        assert float(mart.loc[job, "period_adjusted_lift"]) == pytest.approx(
            adjusted[job], abs=0.001)
