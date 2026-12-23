"""The redesigned dashboard shows the published numbers, works in both themes and leaves the original alone."""

import re
import xml.etree.ElementTree as ET

import pandas as pd
import pytest

from analysis import build_story_workbook as story
from analysis import build_workbook as original

XML = story.workbook()
TREE = ET.fromstring(XML.encode())
MONTHLY = pd.read_csv(original.EXPORTS / "campaign_monthly.csv")
PLAN = pd.read_csv(original.EXPORTS / "call_list_plan.csv").set_index(["approach", "list_called"])


def words(name: str) -> str:
    dashboard = next(d for d in TREE.iter("dashboard") if d.get("name") == name)
    return " ".join("".join(z.itertext()) for z in dashboard.iter("zone") if z.get("type-v2", z.get("type")) == "text")



def test_light_comes_first_and_every_page_has_a_dark_twin():
    names = [d.get("name") for d in TREE.iter("dashboard")]
    assert names == [*story.TITLES, *(f"{title} (dark)" for title in story.TITLES)]
    opened = [w.get("name") for w in TREE.iter("window") if w.get("maximized")]
    assert opened == ["Results"]


@pytest.mark.parametrize("title", story.TITLES)
def test_both_themes_say_and_show_the_same(title):
    assert words(title) == words(f"{title} (dark)")
    light, dark = (next(p for p in story.PAGES if p.name == n) for n in (title, f"{title} (dark)"))
    assert [f"{c} (dark)" for c in light.charts] == dark.charts


def test_every_button_leads_to_a_real_page_and_the_switch_to_its_twin():
    windows = {story.fixed_id("window", p.name): p.name for p in story.PAGES}
    for page in story.PAGES:
        targets = re.findall(r"window-id=&quot;(\{.+?\})&quot;' button-type='(\w+)'", page.xml())
        targets = targets or re.findall(r"window-id=&quot;(\{.+?\})&quot;'\s*button-type='(\w+)'", page.xml())
        assert len(targets) == 3
        (switch,) = [windows[i] for i, kind in targets if kind == "image"]
        assert {switch, page.name} == {page.title, f"{page.title} (dark)"}
        assert all(windows[i].endswith("(dark)") == (page.t is story.DARK) for i, kind in targets if kind == "text")


def test_filters_move_both_themes():
    for column in ("history", "channel", "group_year", "list_called"):
        used = set(re.findall(rf"column='[^']*none:{column}:\w+\]' filter-group='(\d+)'", XML))
        assert len(used) == 1, column


def test_text_fields_are_dimensions():
    for source in story.SOURCES.values():
        for column in source.frame:
            assert source.frame[column].dtype.kind in "if" or column in original.DIMENSIONS, column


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
    shown = month[month["records"] >= story.MONTHLY_MINIMUM]
    assert (shown["subscriptions"] / shown["records"])[lambda s: s.index.str.startswith("2010")].min() > 0.4
    assert month["subscriptions"].idxmax().startswith("2009")


def test_group_numbers_in_the_words():
    groups = story.SOURCES["groups"].frame.query("group_year == 2010").set_index("group")
    rate = (groups["subscriptions"] / groups["records"]).round(2)
    assert list(rate[list(story.GROUPS.values())]) == [0.77, 0.45, 0.35]
    assert all(f"{value:.0%}" in words("Who to call") for value in rate)


def test_yeses_drop_after_the_third_call():
    calls = story.SOURCES["repeats"].frame
    rate = (calls["subscriptions"] / calls["calls"]).groupby([calls["group"], calls["call_number"]]).sum().unstack()
    assert (rate["4th+"] < rate[["1st", "2nd", "3rd"]].min(axis=1)).all()


def test_dots_match_the_calling_plan():
    dots = story.SOURCES["dots"].frame
    names = {v: k for k, v in story.ORDERS.items()}
    for (order, size), grid in dots.groupby(["order", "list_called"]):
        reached = PLAN.loc[(names[order], size), "subscribers_reached"]
        assert len(grid) == 100 and grid["reached"].eq(reached).all()
        assert (grid["dot"] != "Not found").sum() == grid["found"].iloc[0] == round(100 * reached / story.SUBSCRIBERS)
    everyone = PLAN["subscribers_reached"] + PLAN["subscribers_missed"]
    assert everyone.eq(story.SUBSCRIBERS).all()


def test_the_last_four_tenths_cost_more_than_random():
    cost = story.SOURCES["tenths"].frame["calls_each"]
    assert cost[6:].min() > story.RANDOM_CALLS + 2 and cost[:6].max() < story.RANDOM_CALLS + 0.1
