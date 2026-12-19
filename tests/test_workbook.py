"""The Tableau workbook must carry the same data as the exports. Needs `make workbook` first."""

import zipfile
from xml.etree import ElementTree

import pandas as pd
import pytest
from tableauhyperapi import Connection, HyperProcess, Telemetry

from config import ROOT

WORKBOOK = ROOT / "tableau/bank_marketing.twbx"
EXPORTS = sorted((ROOT / "tableau/exports").glob("*.csv"))


@pytest.fixture(scope="module")
def unpacked(tmp_path_factory):
    folder = tmp_path_factory.mktemp("workbook")
    with zipfile.ZipFile(WORKBOOK) as package:
        package.extractall(folder)
    return folder


@pytest.fixture(scope="module")
def layout(unpacked):
    return ElementTree.parse(unpacked / "bank_marketing.twb").getroot()


def test_extracts_hold_exactly_the_exported_rows(unpacked):
    assert len(EXPORTS) == 8
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU,
                      parameters={"log_dir": str(unpacked)}) as hyper:
        for path in EXPORTS:
            expected = pd.read_csv(path)
            with Connection(hyper.endpoint,
                            unpacked / f"Data/exports/{path.stem}.hyper") as connection:
                rows = connection.execute_list_query('SELECT * FROM "Extract"."Extract"')
            actual = pd.DataFrame(rows, columns=expected.columns)
            if "period" in actual:
                actual["period"] = actual["period"].astype(str)
            order = list(expected.columns)
            pd.testing.assert_frame_equal(
                actual.sort_values(order, ignore_index=True),
                expected.sort_values(order, ignore_index=True), check_dtype=False)


def test_three_pages_use_every_chart(layout):
    pages = layout.findall("dashboards/dashboard")
    assert [p.get("name") for p in pages] == [
        "Executive Overview", "Response Drivers", "Predictive Targeting"]
    placed = {z.get("name") for p in pages for z in p.iter("zone") if z.get("name")}
    assert placed == {w.get("name") for w in layout.findall("worksheets/worksheet")}


def test_every_page_credits_the_source(layout):
    for page in layout.findall("dashboards/dashboard"):
        assert "Moro, Rita & Cortez (2014)" in "".join(page.itertext())


def test_rates_are_calculated_from_totals(layout):
    formulas = [c.get("formula") for c in layout.findall("datasources//calculation")]
    assert formulas
    assert all("SUM(" in f and "AVG(" not in f for f in formulas)


def test_shared_filters_belong_to_one_data_file(layout):
    """A filter field with the same name in two files broke the Year filter once published."""
    used = {}
    for found in layout.findall("worksheets/worksheet/table/view/filter"):
        source, field = found.get("column").split("].[")
        used.setdefault(field, set()).add(source)
    shared = {f.get("column").split("].[")[1]
              for f in layout.findall("worksheets/worksheet/table/view/filter")
              if f.get("filter-group")}
    assert len(shared) == 5
    assert all(len(used[field]) == 1 for field in shared)


def test_page_text_matches_the_data(layout):
    pages = {p.get("name"): "".join(p.itertext()) for p in layout.findall("dashboards/dashboard")}
    saved = pd.read_csv(ROOT / "docs/model/model_vs_rule.csv").set_index(["score", "metric"])
    rule = saved.loc[("simple_rule", "capture_top_30")]
    low, high = ((rule[end] - 0.30) * 3_034 for end in ("ci_low", "ci_high"))
    assert low == pytest.approx(300, abs=5) and high == pytest.approx(365, abs=5)
    assert "about 300 to 365" in pages["Predictive Targeting"]
    # "Most of the list is other people" must hold in every year.
    shares = pd.read_csv(ROOT / "tableau/exports/response_segments.csv")
    past = shares[shares["segment"] == "Past subscriber"]
    assert len(past) == 3 and (past["record_share"] < 0.5).all()
    assert "most of the list is other people" in pages["Response Drivers"]


def test_only_the_three_pages_show_as_tabs(layout):
    windows = layout.findall("windows/window")
    assert [w.get("name") for w in windows if w.get("hidden") != "true"] == [
        "Executive Overview", "Response Drivers", "Predictive Targeting"]


def test_every_page_has_working_buttons_to_all_pages(layout):
    """Tableau Public's tabs list every chart, so readers move between pages with these buttons."""
    windows = {w.find("simple-id").get("uuid"): w.get("name") for w in layout.findall("windows/window")}
    ids = [i.get("uuid") for i in layout.iter("simple-id")]
    assert len(ids) == len(set(ids))
    names = ["Executive Overview", "Response Drivers", "Predictive Targeting"]
    for page in layout.findall("dashboards/dashboard"):
        buttons = list(page.iter("button"))
        assert [b.findtext("button-visual-state/caption") for b in buttons] == names
        assert [windows[b.get("action").split('"')[1]] for b in buttons] == names
