"""Build the redesigned Tableau workbook, as a separate file from the original dashboard.

Three pages, each drawn twice: light and dark. It reads the same results as build_workbook.py
and never touches bank_marketing.twbx.
Run with: make story-workbook
"""

import io
import math
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw

from analysis import build_workbook as base
from analysis.build_workbook import DECIMAL, INTEGER, RATE, fixed_id, log, q, sheet_window

OUTPUT = base.ROOT / "tableau/bank_marketing_story.twbx"
WIDTH, HEIGHT, LEFT, RIGHT = 1280, 850, 46, 1234  # page size and side margins, in pixels
FONT = "Arial"
HEADLINE, BIG, NUMBER, TEXT, LABEL, FOOTNOTE = 23, 34, 22, 12, 11, 9  # text sizes, in points


@dataclass(frozen=True)
class Theme:
    """Orange marks what the headline is about, ink is the comparison and the greys are context."""

    name: str
    page: str
    ink: str
    muted: str
    rule: str
    panel: str
    accent: str
    grey: str
    contacts: str
    calls: str
    empty: str

    @property
    def suffix(self) -> str:
        return " (dark)" if self.name == "dark" else ""


LIGHT = Theme("light", "#ffffff", "#1c1c1c", "#5c5c5c", "#d9d9d9", "#f6f5f3", "#c2410c", "#a3a3a3", "#b9b9b9", "#858585", "#e9e9e9")
DARK = Theme("dark", "#15191b", "#f1f3f3", "#aab2b5", "#3a4144", "#1f2527", "#f0723c", "#697276", "#697276", "#9aa4a8", "#30373a")
THEMES = (LIGHT, DARK)

# Plain names for new readers, in calling order.
GROUPS = {"Recent subscriber": "Said yes recently", "New person": "New people", "Past refusal": "Said no before"}
ORDERS = {"Simple rule": "Suggested order", "Model": "Predictive model", "Random order": "Random order"}
YEARS = {2008: "2008 from May", 2009: "2009", 2010: "2010 to November"}
COMPARISONS = {"Recent subscribers vs new people": "Said yes recently vs new people",
               "Mobile vs landline": "Mobile vs landline", "Age 65+ vs other ages": "Age 65+ vs other ages",
               "Students vs other jobs": "Students vs other jobs",
               "Past refusals vs new people": "Said no before vs new people"}
SUBSCRIBERS = 3034  # in the test months; checked against the results in tests/test_story_workbook.py
MONTHLY_MINIMUM = 100  # months with fewer contacts than this have no success rate

base.DIMENSIONS |= {"group_year", "dot_row", "dot_column", "tenth", "year_label", "group", "order", "dot",
                    "group_light", "group_dark", "dot_light", "dot_dark", "bound",
                    "range_light", "range_dark"}
base.CONTINUOUS |= {"bound"}
base.CAPTIONS |= {"history": "Contact history", "channel": "Phone type", "group_year": "Year",
                  "list_called": "Share of the list called", "group": "Contact history",
                  "tenth": "Tenth of the list", "odds": "Odds of a yes", "calls_each": "Calls per subscription"}
base.FORMATS |= {"odds": 'n"   "0.0"x"', "calls_each": DECIMAL, "found": INTEGER, "reached": INTEGER, "shown": DECIMAL}
base.SHARED_FILTERS |= {("groups", "group_year"): 16, ("dots", "list_called"): 17}
for theme in THEMES:  # Tableau stores one palette per field, so each theme colours by its own copy
    base.COLORS[f"group_{theme.name}"] = dict(zip(GROUPS.values(), (theme.accent, theme.ink, theme.grey)))
    base.COLORS[f"dot_{theme.name}"] = {**dict(zip(ORDERS.values(), (theme.accent, theme.ink, theme.grey))),
                                        "Not found": theme.empty}
    base.COLORS[f"range_{theme.name}"] = dict.fromkeys(COMPARISONS.values(), theme.ink)


class Source(base.Source):
    """A prepared table as a Tableau data source."""

    def __init__(self, name: str, frame: pd.DataFrame, calculations=None):
        self.name, self.id, self.frame = name, f"federated.{name}", frame
        self.calculations = calculations or {}


def read(name: str, folder: Path = base.EXPORTS) -> pd.DataFrame:
    return pd.read_csv(folder / f"{name}.csv")


def themed(frame: pd.DataFrame, column: str, prefix: str) -> pd.DataFrame:
    for theme in THEMES:
        frame[f"{prefix}_{theme.name}"] = frame[column]
    return frame


def monthly() -> Source:
    frame = read("campaign_monthly").rename(columns={"year": "campaign_year"})
    frame["history"] = frame["history"].map(GROUPS)
    frame["year_label"] = frame["campaign_year"].map(YEARS)
    return Source("campaign_monthly", frame, {
        "rate": ("Success rate", "SUM([subscriptions]) / SUM([records])", RATE),
        "month_rate": ("Success rate this month", "SUM([subscriptions]) / SUM([records])", "p0%"),
        "cps": ("Calls per subscription", "SUM([calls]) / SUM([subscriptions])", DECIMAL)})


def groups() -> Source:
    frame = read("response_segments").query("segment_type == 'Contact history'")
    frame = frame.rename(columns={"year": "group_year"})[["segment", "group_year", "records", "calls", "subscriptions"]]
    frame["group"] = frame.pop("segment").map(GROUPS)
    frame["group_order"] = frame["group"].map({g: i for i, g in enumerate(GROUPS.values())})
    return Source("groups", themed(frame, "group", "group"), {
        "rate": ("Success rate", "SUM([subscriptions]) / SUM([records])", "p0%"),
        "cps": ("Calls per subscription", "SUM([calls]) / SUM([subscriptions])", DECIMAL)})


def repeats() -> Source:
    frame = read("repeat_calls").query("year in (2009, 2010)")
    frame = frame.groupby(["history", "call_number"], as_index=False)[["calls", "subscriptions"]].sum()
    frame["group"] = frame.pop("history").map(GROUPS)
    frame["call_number"] = frame["call_number"].map({"1": "1st", "2": "2nd", "3": "3rd", "4 or more": "4th+"})
    # The two lower lines nearly touch, so only one of them carries numbers.
    frame["shown"] = (100 * frame["subscriptions"] / frame["calls"]).where(frame["group"] != "Said no before")
    return Source("repeats", themed(frame, "group", "group"), {
        "per100": ("Yes per 100 calls", "100 * SUM([subscriptions]) / SUM([calls])", DECIMAL)})


def odds() -> Source:
    frame = read("same_month_odds").query("comparison in @COMPARISONS").rename(columns={"month_odds_ratio": "odds"})
    frame["comparison"] = frame["comparison"].map(COMPARISONS)
    frame = frame.sort_values("odds", ascending=False, ignore_index=True)
    frame["row_order"] = frame.index
    return Source("odds", frame[["comparison", "row_order", "odds", "day_ci_low", "day_ci_high"]])


def odds_ranges(source: Source) -> Source:
    """The two ends of each 95% range. Colouring by comparison keeps each line in its own row."""
    ends = source.frame.melt(["comparison", "row_order"], ["day_ci_low", "day_ci_high"], "end", "bound")
    return Source("odds_ranges", themed(ends.drop(columns="end"), "comparison", "range"))


def dots() -> Source:
    """A 10 by 10 grid for each order and list size: one dot is 1 of every 100 subscribers."""
    rows = []
    for plan in read("call_list_plan").itertuples():
        found = round(100 * plan.subscribers_reached / SUBSCRIBERS)
        rows += [{"list_called": plan.list_called, "order": ORDERS[plan.approach], "dot_row": dot // 10 + 1,
                  "dot_column": dot % 10 + 1, "found": found, "reached": plan.subscribers_reached,
                  "dot": ORDERS[plan.approach] if dot < found else "Not found"} for dot in range(100)]
    return Source("dots", themed(pd.DataFrame(rows), "dot", "dot"))


def tenths() -> Source:
    frame = read("list_slices", base.ROOT / "docs/results")
    names = ["1st", "2nd", "3rd", *(f"{i}th" for i in range(4, 11))]
    return Source("tenths", pd.DataFrame({"tenth": names, "row_order": range(10), "calls_each": frame["calls_per_subscription"]}))


ODDS = odds()
SOURCES = {source.name: source for source in (monthly(), groups(), repeats(), ODDS, odds_ranges(ODDS), dots(), tenths())}
RANDOM_CALLS = read("call_list_plan").query("approach == 'Random order'")["calls_per_subscription"].iloc[0]
YEAR, MONTH = ("year_label", "None"), ("period", "Month-Trunc")
GROUP, CALL, TENTH = ("group", "None"), ("call_number", "None"), ("tenth", "None")


class Sheet(base.Sheet):
    """A chart with no boxes, gridlines or value axes: its labels carry the numbers."""

    def __init__(self, theme, name, source, hide=(), size=None, text=TEXT, suffix="", peaks=None,
                 minimum=None, scales=(), dash=False, **options):
        self.theme, self.hide, self.size, self.text, self.suffix = theme, hide, size, text, suffix
        self.peaks, self.minimum, self.scales, self.dash = peaks, minimum, scales, dash
        super().__init__(name + theme.suffix, SOURCES[source], **options)

    def filter_xml(self) -> str:
        xml = super().filter_xml()
        if self.minimum:
            field, low = self.minimum
            xml += (f"<filter class='quantitative' column='{self.ref(field)}' included-values='in-range'>"
                    f"<min>{low}</min></filter>")
        return xml

    def xml(self) -> str:
        t = self.theme

        def rule(element, *formats) -> str:
            return f"<style-rule element='{element}'>" + "".join(f"<format {f} />" for f in formats) + "</style-rule>"

        rules = rule("table", "attr='background-color' value='#00000000'") + rule("worksheet", f"attr='color' value='{t.ink}'")
        rules += "".join(rule(e, *(f"attr='line-visibility' scope='{s}' value='off'" for s in ("rows", "cols")))
                         for e in ("table-div", "header-div"))
        rules += "".join(rule(e, "attr='line-visibility' value='off'") for e in ("gridline", "zeroline"))
        rules += rule("worksheet", "attr='display-field-labels' scope='cols' value='false'")
        if self.mark == "Text":
            rules += rule("cell", "attr='text-align' value='left'", f"attr='vertical-align' value='{'center' if self.rows else 'top'}'")
        for field, scope in self.hide:
            discrete = self.data.instance(*field)[0].endswith(("ok]", "nk]"))
            rules += (rule("label", f"attr='display' field='{self.ref(field)}' value='false'") if discrete else
                      rule("axis", f"attr='display' class='0' field='{self.ref(field)}' scope='{scope}' value='false'"))
        rules += "".join(rule(e, "attr='band-color' scope='rows' value='#00000000'") for e in ("pane", "header"))
        rules += rule("axis", f"attr='stroke-color' value='{t.rule}'", "attr='tick-color' value='#00000000'")
        for field in self.cols:
            if (field, "cols") not in self.hide:
                rules += rule("label", f"attr='color' field='{self.ref(field)}' value='{t.muted}'",
                              f"attr='font-size' field='{self.ref(field)}' value='{FOOTNOTE}'")
        if self.line_at is not None:
            rules += rule("refline", f"attr='stroke-color' id='refline0' value='{t.muted if self.dash else t.ink}'",
                          "attr='stroke-size' id='refline0' value='1'",
                          f"attr='line-pattern-only' id='refline0' value='{'dashed' if self.dash else 'solid'}'")
        for field, scope, low, high, kind in self.scales:
            log_scale = " scale='log'" if kind == "log" else ""
            rules += (f"<style-rule element='axis'><encoding attr='space' class='0' field='{self.ref(field)}' "
                      f"field-type='quantitative' max='{high}' min='{low}' range-type='fixed'{log_scale} scope='{scope}' "
                      "type='space' /></style-rule>")
        xml = super().xml().replace("</style><panes>", rules + "</style><panes>")
        if self.minimum:  # the measure filter needs its field declared
            instance = self.data.instance(*self.minimum[0])[1]
            if instance not in xml:
                xml = xml.replace("</datasource-dependencies>", instance + "</datasource-dependencies>", 1)
        xml = xml.replace(f"<run bold='true' fontcolor='{base.INK}' fontsize='26'>",
                          f"<run fontname='{FONT}' bold='true' fontcolor='{t.ink}' fontsize='{self.text}'>")
        if self.suffix:
            xml = xml.replace("&gt;</run>", f"&gt; {self.suffix}</run>")
        marks = f"<format attr='size' value='{self.size}' />" if self.size else ""
        if self.mark == "Bar":  # an outline in the page colour keeps neighbouring bars apart
            marks += f"<format attr='has-stroke' value='true' /><format attr='stroke-color' value='{t.page}' />"
        if self.peaks:  # name only the highest month, or the highest and lowest
            marks += ("<format attr='mark-labels-mode' value='range' />"
                      f"<format attr='mark-labels-range-min' value='{str(self.peaks == 'both').lower()}' />"
                      "<format attr='mark-labels-range-max' value='true' /><format attr='mark-labels-range-scope' value='table' />"
                      f"<format attr='mark-labels-range-field' value='{self.ref(self.label)}' />")
        xml = xml.replace("<format attr='mark-labels-cull' value='true' />", "<format attr='mark-labels-cull' value='false' />")
        above = rule("cell", "attr='text-align' value='center'", "attr='vertical-align' value='top'") if self.mark == "Line" else (
            rule("cell", "attr='text-align' value='right'", "attr='vertical-align' value='center'") if self.mark == "Circle" and self.label else "")
        return xml.replace("</style-rule></style></pane>", marks + "</style-rule>" + above + rule(
            "datalabel", "attr='font-weight' value='bold'", f"attr='color' value='{t.ink}'",
            f"attr='font-size' value='{LABEL}'", "attr='color-mode' value='user'") + "</style></pane>")


SHARED = ("history", "channel")
# Heading, what it means, field, colour name, left edge in pixels.
MEASURES = [("Contacts", "one can take several calls", ("records", "Sum"), "contacts", 135),
            ("Subscriptions", "yes to a term deposit", ("subscriptions", "Sum"), "accent", 325),
            ("Success rate", "subscriptions ÷ contacts", ("rate", "User"), "ink", 515),
            ("Calls made", "all calls to those contacts", ("calls", "Sum"), "calls", 705),
            ("Calls per subscription", "calls ÷ subscriptions", ("cps", "User"), "calls", 895)]
GROUP_COLUMNS = [("Contacts", "one can take several calls", ("records", "Sum"), 330),
                 ("Subscriptions", "yes to a term deposit", ("subscriptions", "Sum"), 530),
                 ("Calls per subscription", "calls ÷ subscriptions", ("cps", "User"), 1060)]


# The month charts run from April 2008 to December 2010, so the year marks can be placed exactly.
FIRST, LAST = pd.Timestamp("2008-04-15"), pd.Timestamp("2010-12-01")
MONTHS = (MONTH, "cols", f"#{FIRST:%Y-%m-%d}#", f"#{LAST:%Y-%m-%d}#", "")
ODDS_LOW, ODDS_HIGH = 0.42, 9


def sheets(t: Theme) -> list[Sheet]:
    result = []
    for name, _, field, paint, _ in MEASURES:
        result += [Sheet(t, f"{name}, all years", "campaign_monthly", mark="Text", label=field, big=True,
                         shared=SHARED, text=NUMBER),
                   Sheet(t, f"{name} by year", "campaign_monthly", rows=[YEAR], cols=[field], label=field, shared=SHARED,
                         paint=getattr(t, paint), hide=[(field, "cols"), (YEAR, "rows")], size=0.72)]
    result += [
        Sheet(t, "Success rate by month", "campaign_monthly", rows=[("month_rate", "User")], cols=[MONTH], mark="Line",
              label=("month_rate", "User"), lod=[("campaign_year", "None")], markers=True, shared=SHARED, paint=t.ink,
              hide=[(("month_rate", "User"), "rows"), (MONTH, "cols")], peaks="both",
              minimum=(("records", "Sum"), MONTHLY_MINIMUM), scales=[MONTHS, (("month_rate", "User"), "rows", 0, 0.68, "")]),
        Sheet(t, "Subscriptions by month", "campaign_monthly", rows=[("subscriptions", "Sum")], cols=[MONTH],
              label=("subscriptions", "Sum"), shared=SHARED, paint=t.accent, scales=[MONTHS], size=0.75,
              hide=[(("subscriptions", "Sum"), "rows"), (MONTH, "cols")], peaks="top")]
    by_group = {"rows": [GROUP], "sort": (GROUP, ("group_order", "Avg"), "ASC"), "filters": {"group_year": [2010]}}
    result += [Sheet(t, f"{name} by group", "groups", mark="Text", label=field, big=True, text=16, hide=[(GROUP, "rows")],
                     **by_group) for name, _, field, _ in GROUP_COLUMNS]
    in_order = {"rows": [("comparison", "None")], "sort": (("comparison", "None"), ("row_order", "Avg"), "ASC")}
    result += [
        Sheet(t, "Success rate by group", "groups", mark="Text", label=("rate", "User"), big=True, text=15,
              hide=[(GROUP, "rows")], **by_group),
        Sheet(t, "Success rate bars", "groups", cols=[("rate", "User")], color=(f"group_{t.name}", "None"), size=0.65,
              hide=[(GROUP, "rows"), (("rate", "User"), "cols")], scales=[(("rate", "User"), "cols", 0, 1, "")], **by_group),
        Sheet(t, "Repeat calls by group", "repeats", rows=[("per100", "User")], cols=[CALL], mark="Line", markers=True,
              color=(f"group_{t.name}", "None"), label=("shown", "Sum"), hide=[(("per100", "User"), "rows")],
              scales=[(("per100", "User"), "rows", 0, 48, "")]),
        Sheet(t, "Odds by comparison", "odds", cols=[("odds", "Avg")], mark="Circle", label=("odds", "Avg"),
              tooltip=[("day_ci_low", "Avg"), ("day_ci_high", "Avg")], paint=t.ink,
              hide=[(("odds", "Avg"), "cols"), (("comparison", "None"), "rows")],
              scales=[(("odds", "Avg"), "cols", ODDS_LOW, ODDS_HIGH, "log")], **in_order),
        Sheet(t, "Odds ranges", "odds_ranges", cols=[("bound", "None")], mark="Line", size=0.5,
              color=(f"range_{t.name}", "None"),
              hide=[(("bound", "None"), "cols"), (("comparison", "None"), "rows")],
              scales=[(("bound", "None"), "cols", ODDS_LOW, ODDS_HIGH, "log")], **in_order),
        Sheet(t, "Calls per subscription by tenth", "tenths", rows=[("calls_each", "Sum")], cols=[TENTH], mark="Line",
              markers=True, label=("calls_each", "Sum"), paint=t.accent, line_at=RANDOM_CALLS, dash=True,
              sort=(TENTH, ("row_order", "Avg"), "ASC"),
              hide=[(("calls_each", "Sum"), "rows")], scales=[(("calls_each", "Sum"), "rows", 0, 15, "")])]
    for order in ORDERS.values():
        only = {"order": [order], "list_called": ["30%"]}
        row, column = ("dot_row", "None"), ("dot_column", "None")
        result += [
            Sheet(t, f"{order}, dots", "dots", rows=[row], cols=[column], mark="Circle", color=(f"dot_{t.name}", "None"),
                  hide=[(row, "rows"), (column, "cols")], filters=only, size=1.6),
            Sheet(t, f"{order}, per 100", "dots", mark="Text", label=("found", "Avg"), big=True, text=BIG, filters=only),
            Sheet(t, f"{order}, count", "dots", mark="Text", label=("reached", "Avg"), big=True, text=10,
                  suffix=f"of {SUBSCRIBERS:,}", filters=only)]
    return result


SHEETS = [sheet for theme in THEMES for sheet in sheets(theme)]
BY_NAME = {sheet.name: sheet for sheet in SHEETS}


class Page:
    """One dashboard in one theme. Everything is placed in pixels."""

    def __init__(self, title: str, theme: Theme):
        self.title, self.t, self.name = title, theme, title + theme.suffix
        self.zones, self.charts, self.controls = [], [], []

    def place(self, x, y, w, h, attributes, body=""):
        self.zones.append(f"<zone h='{round(h * 100000 / HEIGHT)}' id='{len(self.zones) + 3}' w='{round(w * 100000 / WIDTH)}' "
                          f"x='{round(x * 100000 / WIDTH)}' y='{round(y * 100000 / HEIGHT)}' {attributes}>{body}</zone>")

    def text(self, x, y, w, h, *runs, center=False):
        """Runs are (words, size, colour, bold)."""
        align = " fontalignment='1'" if center else ""
        body = "".join(f"<run fontname='{FONT}' bold='{str(bold).lower()}' fontcolor='{color}' fontsize='{size}'{align}>"
                       f"{words.replace('&', '&amp;').replace(chr(10), '&#10;')}</run>" for words, size, color, bold in runs)
        self.place(x, y, w, h, "type='text'", f"<formatted-text>{body}</formatted-text>")

    def titled(self, x, y, w, title, detail, size=TEXT):
        self.text(x, y, w, 44, (f"{title}\n", size, self.t.ink, True), (detail, FOOTNOTE, self.t.muted, False))

    def block(self, x, y, w, h, color):
        self.place(x, y, w, h, "type='empty'", f"<zone-style><format attr='background-color' value='{color}' />"
                   "<format attr='margin' value='0' /></zone-style>")

    def rule(self, y):
        self.block(LEFT, y, RIGHT - LEFT, 1, self.t.rule)

    def advice(self, x, y, h, lines, then=""):
        self.block(x, y, RIGHT - x, h, self.t.panel)
        self.block(x, y, 4, h, self.t.ink)
        ink = self.t.ink
        # Tableau drops runs that are only blank space, so each gap belongs to the words after it.
        runs = [("What to do", TEXT, ink, True)]
        runs += [("\n\n" + line, LABEL, ink, False) for line in lines]
        if then:
            runs += [("\n\nNext: ", LABEL, ink, True), (then, LABEL, ink, False)]
        self.text(x + 12, y + 6, RIGHT - x - 16, h - 10, *runs)

    def chart(self, name, x, y, w, h):
        self.charts.append(name + self.t.suffix)
        self.place(x, y, w, h, f"name={q(name + self.t.suffix)} show-title='false'",
                   "<zone-style><format attr='margin' value='0' /><format attr='padding' value='0' />"
                   "<format attr='background-color' value='#00000000' /></zone-style>")

    def dropdown(self, name, column, x, w, several):
        sheet = BY_NAME[name + self.t.suffix]
        self.controls.append((sheet, column))
        mode = "mode='checkdropdown'" if several else "mode='dropdown' show-all='false'"
        self.place(x, 12, w, 50, f"name={q(sheet.name)} param='{sheet.ref((column, 'None'))}' type='filter' {mode}")

    def button(self, x, w, caption, target, color):
        self.place(x, 26, w, 28, "type='dashboard-object'", (
            f"<button action='tabdoc:goto-sheet window-id=&quot;{fixed_id('window', target)}&quot;' button-type='text'>"
            f"<button-visual-state><caption>{caption}</caption><button-caption-font-style fontcolor='{color}' "
            f"fontname='{FONT}' fontsize='10' /><format attr='background-color' value='{self.t.page}' />"
            "</button-visual-state></button>"))

    def top(self, question, headline, detail):
        """Page links, the light and dark switch, then the finding. The headline's orange words name the orange marks."""
        t, x = self.t, LEFT
        for title, width in TITLES.items():  # Tableau Public shows hidden charts as tabs, so tabs stay off
            if title == self.title:
                self.text(x, 26, width, 28, (title, 10, t.ink, True), center=True)
            else:
                self.button(x, width, title, title + t.suffix, t.muted)
            x += width + 14
        other = LIGHT if t is DARK else DARK
        self.text(556, 26, 80, 28, ("Dark mode", 10, t.muted, False))
        self.place(634, 28, 42, 24, "type='dashboard-object'", (
            f"<button action='tabdoc:goto-sheet window-id=&quot;{fixed_id('window', self.title + other.suffix)}&quot;' "
            f"button-type='image'><button-visual-state><image-path>Image/switch_{t.name}.png</image-path>"
            f"<tooltip-text>Switch to {other.name} mode</tooltip-text></button-visual-state></button>"))
        self.text(LEFT, 62, 1000, 28, (question, LABEL, t.muted, False))
        self.text(LEFT, 90, 1188, 46, *((words, HEADLINE, t.accent if marked else t.ink, True) for words, marked in headline))
        self.text(LEFT, 136, 1188, 30, (detail, TEXT, t.muted, False))
        self.rule(174)

    def footnote(self, words):
        self.text(LEFT, 788, 1188, 46, (f"{words} {base.SOURCE}", FOOTNOTE, self.t.muted, False))

    def xml(self) -> str:
        used = sorted({BY_NAME[c].data.name for c in self.charts})
        listed = "".join(f"<datasource caption={q(n.replace('_', ' '))} name='{SOURCES[n].id}' />" for n in used)
        dependencies = ""
        for name in used:
            columns = sorted({c for sheet, c in self.controls if sheet.data.name == name})
            if columns:
                data = SOURCES[name]
                dependencies += (f"<datasource-dependencies datasource='{data.id}'>" + "".join(data.column(c) for c in columns)
                                 + "".join(data.instance(c, "None")[1] for c in columns) + "</datasource-dependencies>")
        style = (f"<style><style-rule element='table'><format attr='background-color' value='{self.t.page}' /></style-rule>"
                 + "".join(f"<style-rule element='{e}'><format attr='color' value='{self.t.ink}' />"
                           f"<format attr='font-size' value='{FOOTNOTE}' /></style-rule>"
                           for e in ("quick-filter", "quick-filter-title")) + "</style>")
        return (f"<dashboard name={q(self.name)}>{style}<size maxheight='{HEIGHT}' maxwidth='{WIDTH}' "
                f"minheight='{HEIGHT}' minwidth='{WIDTH}' /><datasources>{listed}</datasources>{dependencies}"
                # Zones beside the empty base layer float, so each keeps its exact place.
                f"<zones><zone h='100000' id='2' type='layout-basic' w='100000' x='0' y='0' />{''.join(self.zones)}</zones>"
                f"<simple-id uuid='{fixed_id('sheet', self.name)}' /></dashboard>")

    def window(self, first: bool) -> str:
        views = "".join(f"<viewpoint name={q(c)}><zoom type='entire-view' /></viewpoint>" for c in self.charts)
        return (f"<window class='dashboard'{' maximized=\"true\"' if first else ''} name={q(self.name)}><viewpoints>{views}"
                f"</viewpoints><active id='-1' /><simple-id uuid='{fixed_id('window', self.name)}' /></window>")


def results(t: Theme) -> Page:
    page = Page("Results", t)
    page.top("A Portuguese bank phoned people to sell term deposits (savings locked away for a fixed period). "
             "Did its calling get better?",
             [("The success rate soared, but ", False), ("subscriptions fell by about half in 2010", True)],
             "In 2010, 52.1% of contacts said yes, up from 19.5% in 2009. But the bank made far fewer contacts: "
             "2,058, down from 11,440.")
    page.dropdown("Contacts by year", "history", 900, 165, several=True)
    page.dropdown("Contacts by year", "channel", 1070, 164, several=True)
    page.text(LEFT, 232, 88, 34, ("All years", LABEL, t.ink, True))
    for name, meaning, _, _, x in MEASURES:
        page.titled(x, 180, 186, name, meaning, LABEL)
        page.chart(f"{name}, all years", x, 226, 180, 44)
        page.chart(f"{name} by year", x + 4, 280, 180, 234)
    for i, (year, note) in enumerate((("2008", "from May"), ("2009", ""), ("2010", "to November"))):
        page.titled(LEFT, 298 + 78 * i, 88, year, note)
    page.titled(1080, 180, 170, "What happened", "all contacts together", LABEL)
    for i, (what, detail) in enumerate((("Most contacts", "Under 1 in 20 said yes."),
                                        ("Most subscriptions", "About 1 in 5 said yes."),
                                        ("Few contacts", "Over half said yes."))):
        page.titled(1080, 298 + 78 * i, 170, what, detail, LABEL)
    page.rule(272)
    page.rule(524)
    for x, name, finding, measure in ((LEFT, "Success rate by month", "Success stayed above 40% through 2010", "Success rate each month"),
                                      (466, "Subscriptions by month", "Subscriptions peaked in 2009", "Subscriptions each month")):
        page.titled(x, 532, 400, finding, measure)
        page.block(x + 4, 754, 390, 1, t.rule)
        for year in (2008, 2009, 2010):
            start = max(0, (pd.Timestamp(f"{year}-01-01") - pd.Timedelta(days=15) - FIRST) / (LAST - FIRST))
            if start:
                page.block(x + 4 + 390 * start, 582, 1, 190, t.rule)
            page.text(x + 390 * start, 754, 60, 22, (str(year), FOOTNOTE, t.muted, False))
        page.chart(name, x + 4, 582, 390, 172)
    page.advice(882, 540, 140, ["Never judge a campaign by its success rate alone. Show subscriptions beside it."],
                "Who should the bank call first?")
    page.footnote(f"2008 starts in May, 2010 ends in November. Success rate is not shown for months with under {MONTHLY_MINIMUM} "
                  "contacts. Headings describe all contacts together.")
    return page


def who_to_call(t: Theme) -> Page:
    page = Page("Who to call", t)
    page.top("The bank cannot call everyone, so who should come first? Their history with the bank is the best clue.",
             [("People who said yes to a recent campaign", True), (" are the most likely to subscribe", False)],
             "In 2010, 77% of them took a term deposit, against 45% of new people and 35% of people who said no before.")
    page.dropdown("Contacts by group", "group_year", 1090, 144, several=False)
    page.titled(LEFT, 180, 250, "Contact history", "results for the year chosen above", LABEL)
    for i, (name, detail) in enumerate((("Said yes recently", "Said yes to an earlier campaign,\nlast contacted within 27 days"),
                                        ("New people", "Never contacted\nin an earlier campaign"),
                                        ("Said no before", "Contacted in an earlier campaign\nbut did not say yes"))):
        page.text(LEFT, 241 + 76 * i, 270, 70, (f"{name}\n", TEXT, t.ink, True), (detail, FOOTNOTE, t.muted, False))
    for name, meaning, _, x in GROUP_COLUMNS:
        page.titled(x, 180, 175, name, meaning, LABEL)
        page.chart(f"{name} by group", x, 238, 170, 228)
    page.titled(730, 180, 200, "Success rate", "subscriptions ÷ contacts", LABEL)
    for i in range(3):
        page.block(734, 263 + 76 * i, 230, 26, t.empty)
    page.chart("Success rate bars", 734, 238, 230, 228)
    page.chart("Success rate by group", 970, 238, 80, 228)
    page.rule(470)
    page.titled(LEFT, 478, 420, "Yeses drop after the third call", "Yes per 100 calls, by call number, 2009-2010")
    page.chart("Repeat calls by group", LEFT, 524, 300, 256)
    for y, name, bold in ((632, "Said yes recently", True), (716, "New people", False),
                          (736, "Said no before", False)):
        page.text(346, y, 140, 24, (name, 10, t.muted if name == "Said no before" else t.ink, bold))
    page.titled(494, 478, 400, "Recent history matters more than age or job", "Odds of a yes, first group against second, same month")
    left, width, step = 700, 180, 40
    for ratio, words in ((0.5, "0.5x"), (1, "Equal"), (2, "2x"), (4, "4x")):
        x = left + width * math.log(ratio / ODDS_LOW) / math.log(ODDS_HIGH / ODDS_LOW)
        page.block(x, 532, 1, 5 * step, t.ink if ratio == 1 else t.rule)
        page.text(x - 22, 736, 46, 22, (words, FOOTNOTE, t.muted, False), center=True)
    for i, comparison in enumerate(ODDS.frame["comparison"]):
        page.text(494, 532 + step * i + 8, 215, 24, (comparison, 10, t.ink, False))
    page.chart("Odds ranges", left, 532, width, 5 * step)
    page.chart("Odds by comparison", left, 532, width, 5 * step)
    page.advice(902, 484, 290, [
        "1. Call people who said yes recently first, then new people, then those who said no.",
        "2. In each group, call mobiles before landlines.",
        "3. Test up to three calls to people who said yes recently. The gain is not proven.",
        "4. Do not pick people by age or job: most of that gap is timing."], "How much does this order help?")
    page.footnote("The data does not say what earlier campaigns sold. Half of those who said yes recently had been contacted within "
                  "the past 5 days, so some may be part of the same sale. Lines beside the dots show 95% ranges. Twice the odds is not "
                  "twice as many yeses. These are patterns, not proof of cause.")
    return page


def calling_order(t: Theme) -> Page:
    page = Page("Calling order", t)
    page.top("If the bank can only call part of its list each month, how much does the calling order matter?",
             [("Calling the best 30% of people first", True), (" finds 41% of all subscribers", False)],
             "Random order finds 30%. The suggested order reached about 340 more subscribers over 18 test months.")
    page.dropdown("Suggested order, dots", "list_called", 1070, 164, several=False)
    page.text(LEFT, 180, 1188, 26, ("Each dot is 1 of every 100 people who subscribed. Colored dots are those found after calling "
                                    "the share of the list chosen above.", 10, t.muted, False))
    details = {"Suggested order": "Recent yes first, earlier\nno last; mobiles first",
               "Predictive model": "Statistical ranking\nby likely yes", "Random order": "No ranking\n "}
    for i, order in enumerate(ORDERS.values()):
        x = LEFT + 400 * i
        page.chart(f"{order}, dots", x, 210, 190, 200)
        page.chart(f"{order}, per 100", x + 198, 206, 150, 58)
        page.text(x + 198, 264, 180, 40, ("of every 100\nsubscribers found", 10, t.ink, False))
        page.text(x + 198, 306, 190, 66, (f"{order}\n", TEXT, t.ink, True), (details[order], FOOTNOTE, t.muted, False))
        page.chart(f"{order}, count", x + 200, 380, 150, 26)
    page.rule(430)
    page.titled(LEFT, 438, 780, "After 60% of the list, each yes takes far more calls",
                "Calls per subscription in the suggested order, from the first tenth of the list to the last")
    page.block(LEFT + 0.6 * 792, 486, 0.4 * 792, 268, t.panel)
    page.text(LEFT + 0.6 * 792 + 6, 726, 180, 24, ("Last 40% of the list", 10, t.ink, True))
    page.chart("Calls per subscription by tenth", LEFT, 488, 792, 290)
    page.text(LEFT, 580, 160, 22, (f"Random order: {RANDOM_CALLS:.1f}", FOOTNOTE, t.muted, False))
    page.advice(882, 444, 262, [
        "1. Test it first: call half of each list in this order, half in random order. About 5 months, or 19 if the true "
        "gain is half as large.",
        "2. When cutting calls, check the last 40% of the list first. 60% is a guide, not a rule.",
        "3. Skip the model. In 2010 the two orders were nearly level (44.6% and 43.5%), and this one is simpler."])
    page.footnote("Tested April 2009 to November 2010. The 340 has a 95% range of about 300 to 365. The order was chosen after "
                  "seeing all years, so may do less well.")
    return page


TITLES = {"Results": 86, "Who to call": 100, "Calling order": 112}  # page names and link widths
PAGES = [build(theme) for theme in THEMES for build in (results, who_to_call, calling_order)]


def workbook() -> str:
    return (
        "<?xml version='1.0' encoding='utf-8' ?>\n"
        "<workbook source-build='0.0.0 (0000.0.0.0)' source-platform='mac' version='18.1' "
        "xmlns:user='http://www.tableausoftware.com/xml/user'>"
        "<document-format-change-manifest><BasicButtonObject /><BasicButtonObjectTextSupport />"
        "<SheetIdentifierTracking /><WindowsPersistSimpleIdentifiers /><WorksheetBackgroundTransparency />"
        "</document-format-change-manifest><preferences />"
        f"<style><style-rule element='all'><format attr='font-family' value='{FONT}' /></style-rule></style>"
        f"<datasources>{''.join(s.xml() for s in SOURCES.values())}</datasources>"
        f"<worksheets>{''.join(s.xml() for s in SHEETS)}</worksheets>"
        f"<dashboards>{''.join(p.xml() for p in PAGES)}</dashboards>"
        f"<windows>{''.join(p.window(i == 0) for i, p in enumerate(PAGES))}{''.join(sheet_window(s) for s in SHEETS)}"
        "</windows></workbook>")


def switch(theme: Theme) -> bytes:
    """The picture on the light and dark switch: off on light pages, on on dark ones."""
    on = theme is DARK
    picture = Image.new("RGBA", (720, 400))
    draw = ImageDraw.Draw(picture)
    draw.rounded_rectangle((10, 10, 710, 390), 190, fill=theme.accent if on else "#b9b9b9")
    draw.ellipse((370, 50, 670, 350) if on else (50, 50, 350, 350), fill=theme.page)
    file = io.BytesIO()
    picture.resize((144, 80), Image.LANCZOS).save(file, "PNG")
    return file.getvalue()


def main() -> None:
    with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("bank_marketing_story.twb", workbook())
        for theme in THEMES:
            package.writestr(f"Image/switch_{theme.name}.png", switch(theme))
        base.write_extracts(Path(folder), SOURCES)
        for name in SOURCES:
            package.write(Path(folder) / f"{name}.hyper", f"Data/exports/{name}.hyper")
    log.info("saved %s (%d charts, %d pages)", OUTPUT.relative_to(base.ROOT), len(SHEETS), len(PAGES))


if __name__ == "__main__":
    main()
