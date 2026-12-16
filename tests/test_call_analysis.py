"""Run the saved call-count queries and compare them with pandas on the source file."""

import numpy as np
import pandas as pd
import pytest

from config import RAW_CSV, ROOT, get_engine


def run_saved_query(file_name: str, position: int) -> pd.DataFrame:
    """Run one statement from a saved analysis file, so the test covers the real query."""
    lines = (ROOT / "sql/analysis" / file_name).read_text().splitlines()
    sql = "\n".join(line for line in lines if not line.startswith("\\echo"))
    statements = [part for part in sql.split(";") if part.strip()]
    return pd.read_sql(statements[position], get_engine())


@pytest.fixture(scope="module")
def source() -> pd.DataFrame:
    frame = pd.read_csv(RAW_CSV, sep=";", usecols=["campaign", "y"])
    frame["yes"] = (frame["y"] == "yes").astype(int)
    return frame


def test_one_row_per_call_does_not_double_count(source):
    result = run_saved_query("06_contact_count.sql", 2)
    assert result["calls"].sum() == source["campaign"].sum() == 105_754
    assert result["subscriptions"].sum() == source["yes"].sum() == 4_640
    assert (result["calls_2008"] + result["calls_2009_10"] == result["calls"]).all()


def test_calls_and_subscriptions_by_call_number(source):
    result = run_saved_query("06_contact_count.sql", 2).set_index("call_number")
    for label, first, last in [("1", 1, 1), ("2", 2, 2), ("3", 3, 3),
                               ("4-10", 4, 10), ("11+", 11, 10_000)]:
        calls = np.clip(source["campaign"] - first + 1, 0, last - first + 1).sum()
        yes = source.loc[source["campaign"].between(first, last), "yes"].sum()
        assert result.loc[label, "calls"] == calls
        assert result.loc[label, "subscriptions"] == yes


def test_cap_savings(source):
    result = run_saved_query("06_contact_count.sql", 3).set_index("cap")
    assert list(result.index) == [3, 5, 10]
    for cap in result.index:
        over = source[source["campaign"] > cap]
        assert result.loc[cap, "calls_saved"] == (over["campaign"] - cap).sum()
        assert result.loc[cap, "subscriptions_missed"] == over["yes"].sum()
