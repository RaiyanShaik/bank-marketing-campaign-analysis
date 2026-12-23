"""The dashboard shows the published numbers, works in both themes and carries the right data."""

import re
import xml.etree.ElementTree as ET
import zipfile

import pandas as pd
import pytest
from tableauhyperapi import Connection, HyperProcess, Telemetry

from analysis import build_workbook as built
from analysis import tableau_parts as parts

XML = built.workbook()
TREE = ET.fromstring(XML.encode())
MONTHLY = pd.read_csv(parts.EXPORTS / "campaign_monthly.csv")
PLAN = pd.read_csv(parts.EXPORTS / "call_list_plan.csv").set_index(["approach", "list_called"])


def words(name: str) -> str:
    dashboard = next(d for d in TREE.iter("dashboard") if d.get("name") == name)
    return " ".join("".join(z.itertext()) for z in dashboard.iter("zone") if z.get("type-v2", z.get("type")) == "text")



def test_light_comes_first_and_every_page_has_a_dark_twin():
    names = [d.get("name") for d in TREE.iter("dashboard")]
    assert names == [*built.TITLES, *(f"{title} (dark)" for title in built.TITLES)]
    opened = [w.get("name") for w in TREE.iter("window") if w.get("maximized")]
    assert opened == ["Results"]


@pytest.mark.parametrize("title", built.TITLES)
def test_both_themes_say_and_show_the_same(title):
    assert words(title).replace("Light mode", "Dark mode") == words(f"{title} (dark)")
    light, dark = (next(p for p in built.PAGES if p.name == n) for n in (title, f"{title} (dark)"))
    assert [f"{c} (dark)" for c in light.charts] == dark.charts


def test_every_button_leads_to_a_real_page_and_the_switch_to_its_twin():
    windows = {built.fixed_id("window", p.name): p.name for p in built.PAGES}
    for page in built.PAGES:
        targets = re.findall(r"window-id=&quot;(\{.+?\})&quot;' button-type='(\w+)'", page.xml())
        targets = targets or re.findall(r"window-id=&quot;(\{.+?\})&quot;'\s*button-type='(\w+)'", page.xml())
        assert len(targets) == 3
        (switch,) = [windows[i] for i, kind in targets if kind == "image"]
        assert {switch, page.name} == {page.title, f"{page.title} (dark)"}
        assert all(windows[i].endswith("(dark)") == (page.t is built.DARK) for i, kind in targets if kind == "text")


def test_the_switch_names_the_mode_you_are_in():
    for page in built.PAGES:
        assert re.findall(r">(\w+ mode)</run>", page.xml()) == [f"{page.t.name.capitalize()} mode"]


def test_filters_move_both_themes():
    for column in ("history", "channel", "group_year", "list_called"):
        used = set(re.findall(rf"column='[^']*none:{column}:\w+\]' filter-group='(\d+)'", XML))
        assert len(used) == 1, column


def test_text_fields_are_dimensions():
    for source in built.SOURCES.values():
        for column in source.frame:
            assert source.frame[column].dtype.kind in "if" or column in parts.DIMENSIONS, column


def test_yearly_numbers_in_the_words():
    year = MONTHLY.groupby("year")[["records", "subscriptions"]].sum()
    rate = year["subscriptions"] / year["records"]
    text = words("Results")
    for part in (f"{rate[2010]:.1%}", f"{rate[2009]:.1%}", f"{year['records'][2010]:,}", f"{year['records'][2009]:,}"):
        assert part in text
    assert 0.45 < year["subscriptions"][2010] / year["subscriptions"][2009] < 0.55  # "fell by about half"
    assert rate[2008] < 1 / 20 and 0.18 < rate[2009] < 0.22 and rate[2010] > 0.5


def test_monthly_headings():
    month = MONTHLY.groupby("period")[["records", "subscriptions"]].sum()
    shown = month[month["records"] >= built.MONTHLY_MINIMUM]
    assert (shown["subscriptions"] / shown["records"])[lambda s: s.index.str.startswith("2010")].min() > 0.4
    assert month["subscriptions"].idxmax().startswith("2009")


def test_group_numbers_in_the_words():
    groups = built.SOURCES["groups"].frame.query("group_year == 2010").set_index("group")
    rate = (groups["subscriptions"] / groups["records"]).round(2)
    assert list(rate[list(built.GROUPS.values())]) == [0.77, 0.45, 0.35]
    assert all(f"{value:.0%}" in words("Who to call") for value in rate)


def test_yeses_drop_after_the_third_call():
    calls = built.SOURCES["repeats"].frame
    rate = (calls["subscriptions"] / calls["calls"]).groupby([calls["group"], calls["call_number"]]).sum().unstack()
    assert (rate["4th+"] < rate[["1st", "2nd", "3rd"]].min(axis=1)).all()


def test_dots_match_the_calling_plan():
    dots = built.SOURCES["dots"].frame
    names = {v: k for k, v in built.ORDERS.items()}
    for (order, size), grid in dots.groupby(["order", "list_called"]):
        reached = PLAN.loc[(names[order], size), "subscribers_reached"]
        assert len(grid) == 100 and grid["reached"].eq(reached).all()
        assert (grid["dot"] != "Not found").sum() == grid["found"].iloc[0] == round(100 * reached / built.SUBSCRIBERS)
    everyone = PLAN["subscribers_reached"] + PLAN["subscribers_missed"]
    assert everyone.eq(built.SUBSCRIBERS).all()


def test_the_last_four_tenths_cost_more_than_random():
    cost = built.SOURCES["tenths"].frame["calls_each"]
    assert cost[6:].min() > built.RANDOM_CALLS + 2 and cost[:6].max() < built.RANDOM_CALLS + 0.1


def test_the_saved_workbook_is_current_and_holds_the_same_data(tmp_path):
    """Needs `make workbook` first."""
    with zipfile.ZipFile(built.OUTPUT) as package:
        package.extractall(tmp_path)
    assert (tmp_path / "bank_marketing_story.twb").read_text(encoding="utf-8") == XML
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters={"log_dir": str(tmp_path)}) as hyper:
        for name, source in built.SOURCES.items():
            with Connection(hyper.endpoint, tmp_path / f"Data/exports/{name}.hyper") as connection:
                rows = connection.execute_list_query('SELECT * FROM "Extract"."Extract"')
            saved, order = pd.DataFrame(rows, columns=source.frame.columns), list(source.frame.columns)
            if "period" in saved:
                saved["period"] = saved["period"].astype(str)
            pd.testing.assert_frame_equal(saved.sort_values(order, ignore_index=True),
                                          source.frame.sort_values(order, ignore_index=True), check_dtype=False)


def test_every_page_credits_the_source():
    assert all("Moro, Rita & Cortez (2014)" in words(p.name) for p in built.PAGES)


def test_rates_are_calculated_from_totals():
    formulas = [c.get("formula") for c in TREE.findall("datasources//calculation")]
    assert formulas and all("SUM(" in f and "AVG(" not in f for f in formulas)


def test_a_shared_filter_belongs_to_one_table():
    """A filter field with the same name in two tables broke the Year filter once published."""
    used, shared = {}, set()
    for found in TREE.findall("worksheets/worksheet/table/view/filter"):
        source, field = found.get("column").split("].[")
        used.setdefault(field, set()).add(source)
        if found.get("filter-group"):
            shared.add(field)
    assert len(shared) == 4 and all(len(used[field]) == 1 for field in shared)


def test_the_range_on_the_gain():
    saved = pd.read_csv(parts.ROOT / "docs/model/model_vs_rule.csv").set_index(["score", "metric"])
    rule = saved.loc[("simple_rule", "capture_top_30")]
    low, high = ((rule[end] - 0.30) * built.SUBSCRIBERS for end in ("ci_low", "ci_high"))
    assert low == pytest.approx(300, abs=5) and high == pytest.approx(365, abs=5)
    assert "about 300 to 365" in words("Calling order")


def test_only_the_pages_show_as_tabs():
    shown = [w.get("name") for w in TREE.findall("windows/window") if w.get("hidden") != "true"]
    assert shown == [p.name for p in built.PAGES]
