"""Build the Tableau workbook (three dashboard pages) from tableau/exports/.

A .twbx file is a zip holding one XML workbook and its data files. Tableau Public accepts only
its own extract format (.hyper), so each CSV is converted first. Writing it here keeps the
dashboards reproducible: after `make export`, `make workbook` rebuilds them.
Run with: make workbook
"""

import logging
import tempfile
import uuid
import zipfile
from pathlib import Path
from xml.sax.saxutils import quoteattr

import pandas as pd
from tableauhyperapi import (
    Connection, CreateMode, HyperProcess, Inserter, SqlType, TableDefinition, TableName,
    Telemetry,
)

from config import ROOT

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("build_workbook")

EXPORTS = ROOT / "tableau/exports"
OUTPUT = ROOT / "tableau/bank_marketing.twbx"
BLUE, ORANGE, GREEN, GRAY, INK, MUTED = (
    "#257de0", "#f47230", "#00b894", "#8c8c8c", "#191919", "#666666")
SOURCE = "Source: Moro, Rita & Cortez (2014), UCI Bank Marketing, CC BY 4.0."
INTEGER, RATE, DECIMAL = "n#,##0;-#,##0", "p0.0%", "n#,##0.0;-#,##0.0"
TWO_DECIMALS = "n#,##0.00;-#,##0.00"

# A filter shared by several charts needs a field name no other file filters on. Otherwise Tableau
# saves one filter across all those files, and on Tableau Public it then moves only one chart.
RENAMED = {"campaign_monthly": {"year": "campaign_year"},
           "response_segments": {"year": "segment_year"}}
# Filters that move every chart built from the same file: (file, field) -> Tableau's group number.
SHARED_FILTERS = {("campaign_monthly", "campaign_year"): 11, ("campaign_monthly", "history"): 12,
                  ("campaign_monthly", "channel"): 13, ("response_segments", "segment_year"): 14,
                  ("call_list_plan", "list_called"): 15}

DIMENSIONS = {"year", "campaign_year", "segment_year", "list_called", "step", "history", "channel", "segment_type", "segment", "call_number",
              "comparison", "still_clear", "approach", "period", "share_called", "recall",
              "precision", "mean_predicted", "actual_rate", "bin"}
CONTINUOUS = {"share_called", "recall", "precision", "mean_predicted", "actual_rate"}
CAPTIONS = {"campaign_year": "Year", "segment_year": "Year",
            "list_called": "Share of the list we can call", "mean_predicted": "Predicted response", "actual_rate": "Actual response",
            "recall": "Share of subscribers found", "share_called": "Share of list called",
            "precision": "Response among those called", "step": "Tenth of the list (1 = call first)",
            "call_number": "Call number", "month_odds_ratio": "Odds ratio",
            "day_ci_low": "95% interval, low", "day_ci_high": "95% interval, high",
            "still_clear": "Is the difference clear?"}
FORMATS = {**dict.fromkeys(["recall", "share_called", "precision"], "p0%"),
           **dict.fromkeys(["record_share", "subscription_share"], "p0%"),
           **dict.fromkeys(["people_called", "subscribers_reached", "subscribers_missed",
                            "extra_vs_random"], INTEGER),
           "calls_per_subscription": DECIMAL,
           **dict.fromkeys(["mean_predicted", "actual_rate"], "p0%"),
           **dict.fromkeys(["calls", "subscriptions", "records"], INTEGER),
           **dict.fromkeys(["lift", "month_odds_ratio", "day_ci_low", "day_ci_high"], TWO_DECIMALS)}

# Calculated fields per data file: name -> (caption, formula, format).
CALCULATIONS = {
    "campaign_monthly": {
        "rate": ("Response rate", "SUM([subscriptions]) / SUM([records])", RATE),
        "cps": ("Calls per subscription", "SUM([calls]) / SUM([subscriptions])", DECIMAL)},
    "response_segments": {
        "cps": ("Calls per subscription", "SUM([calls]) / SUM([subscriptions])", DECIMAL),
        "index": ("Actual ÷ expected subscriptions",
                  "SUM([subscriptions]) / SUM([expected_subscriptions])", TWO_DECIMALS)},
    "repeat_calls": {
        "per100": ("Yes per 100 calls", "100 * SUM([subscriptions]) / SUM([calls])", DECIMAL)},
}
COLORS = {
    "history": {"Recent subscriber": BLUE, "New person": ORANGE, "Past refusal": GREEN},
    "approach": {"Simple rule": ORANGE, "Model": BLUE, "Random order": GRAY},
    "still_clear": {"Clear": BLUE, "Not clear": GRAY}}
PREFIX = {"None": "none", "Sum": "sum", "Avg": "avg", "User": "usr", "Month-Trunc": "tmn"}


def q(text) -> str:
    return quoteattr(str(text))


class Source:
    """One CSV file as a Tableau data source."""

    def __init__(self, name: str):
        self.name, self.id = name, f"federated.{name}"
        self.frame = pd.read_csv(EXPORTS / f"{name}.csv").rename(
            columns=RENAMED.get(name, {}))
        self.calculations = CALCULATIONS.get(name, {})

    def datatype(self, column: str) -> str:
        if column == "period":
            return "date"
        kind = self.frame[column].dtype.kind
        return {"i": "integer", "f": "real"}.get(kind, "string")

    def column(self, name: str) -> str:
        if name in self.calculations:
            caption, formula, number = self.calculations[name]
            return (f"<column caption={q(caption)} datatype='real' default-format={q(number)} "
                    f"name='[Calculation_{name}]' role='measure' type='quantitative'>"
                    f"<calculation class='tableau' formula={q(formula)} /></column>")
        kind = self.datatype(name)
        dimension = name in DIMENSIONS
        scale = ("quantitative" if not dimension or name in CONTINUOUS
                 else "nominal" if kind == "string" else "ordinal")
        caption = CAPTIONS.get(name, name.replace("_", " ").capitalize())
        number = f" default-format={q(FORMATS[name])}" if name in FORMATS else ""
        return (f"<column caption={q(caption)} datatype='{kind}'{number} name='[{name}]' "
                f"role='{'dimension' if dimension else 'measure'}' type='{scale}' />")

    def instance(self, name: str, how: str) -> tuple[str, str]:
        """Field as used on a shelf: (its name, its XML)."""
        if how == "User":
            full, scale = f"Calculation_{name}", "quantitative"
        elif how == "None" and name not in CONTINUOUS:
            full, scale = name, "nominal" if self.datatype(name) == "string" else "ordinal"
        else:
            full, scale = name, "quantitative"
        short = f"[{PREFIX[how]}:{full}:{scale[0]}k]"
        return short, (f"<column-instance column='[{full}]' derivation='{how}' name='{short}' "
                       f"pivot='key' type='{scale}' />")

    def xml(self) -> str:
        maps = "".join(
            f"<encoding attr='color' field='{self.instance(c, 'None')[0]}' type='palette'>"
            + "".join(f"<map to='{color}'><bucket>&quot;{value}&quot;</bucket></map>"
                      for value, color in COLORS[c].items()) + "</encoding>"
            for c in self.frame.columns if c in COLORS)
        colored = [c for c in self.frame.columns if c in COLORS]
        style = f"<style><style-rule element='mark'>{maps}</style-rule></style>" if maps else ""
        return (
            f"<datasource caption={q(self.name.replace('_', ' '))} inline='true' "
            f"name='{self.id}' version='18.1'><connection class='federated'><named-connections>"
            f"<named-connection caption='{self.name}' name='hyper.{self.name}'>"
            f"<connection class='hyper' dbname='Data/exports/{self.name}.hyper' "
            "default-settings='yes' schema='Extract' sslmode='' tablename='Extract' "
            "username='tableau_internal_user' /></named-connection></named-connections>"
            f"<relation connection='hyper.{self.name}' name='Extract' "
            "table='[Extract].[Extract]' type='table' /></connection>"
            "<aliases enabled='yes' />"
            + "".join(self.column(c) for c in [*self.frame.columns, *self.calculations])
            + "".join(self.instance(c, "None")[1] for c in colored) + style + "</datasource>")


SOURCES = {name: Source(name) for name in (
    "campaign_monthly", "response_segments", "repeat_calls", "same_month_odds",
    "targeting_gains", "targeting_deciles", "calibration", "call_list_plan")}


def fixed_id(kind: str, name: str) -> str:
    """A repeatable id for a sheet or its window, so page buttons know where to go."""
    return "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, f"{kind}/{name}")).upper() + "}"


class Sheet:
    """One chart. Fields are (column, how) pairs."""

    def __init__(self, name, source, title="", rows=(), cols=(), mark="Bar", color=None,
                 label=None, lod=(), tooltip=(), filters=None, shared=(), sort=None, line_at=None,
                 paint=BLUE, big=False, ranges=None, template=None, axis=None,
                 wide=None, markers=False):
        self.__dict__.update({k: v for k, v in locals().items() if k != "self"})
        self.data = SOURCES[source] if isinstance(source, str) else source
        self.filters = filters or {}

    def ref(self, field) -> str:
        return f"[{self.data.id}].{self.data.instance(*field)[0]}"

    def filter_xml(self) -> str:
        parts = []
        for column in self.shared:
            level = self.data.instance(column, "None")[0]
            parts.append(
                f"<filter class='categorical' column='[{self.data.id}].{level}' "
                f"filter-group='{SHARED_FILTERS[self.data.name, column]}'><groupfilter function='level-members' level='{level}' "
                "user:ui-enumeration='all' user:ui-marker='enumerate' /></filter>")
        for column, values in self.filters.items():
            level = self.data.instance(column, "None")[0]
            members = [
                f"<groupfilter function='member' level='{level}' "
                f"member={q(f'\"{v}\"' if isinstance(v, str) else v)} />" for v in values]
            body = members[0] if len(members) == 1 else (
                "<groupfilter function='union' user:ui-domain='database' "
                "user:ui-enumeration='inclusive' user:ui-marker='enumerate'>"
                + "".join(members) + "</groupfilter>")
            group = SHARED_FILTERS.get((self.data.name, column))
            group = f" filter-group='{group}'" if group else ""
            parts.append(f"<filter class='categorical' column='[{self.data.id}].{level}'{group}>"
                         f"{body}</filter>")
        return "".join(parts)

    def xml(self) -> str:
        filtered = [*self.shared, *self.filters]
        fields = {*self.rows, *self.cols, *self.lod, *self.tooltip, *((c, "None") for c in filtered),
                  *(f for f, _ in self.template or ())}
        fields |= {f for f in (self.color, self.label, self.sort and self.sort[0],
                               self.sort and self.sort[1]) if f}
        needed = {f[0] for f in fields}
        if any(how == "User" for _, how in fields):  # calculations need their inputs declared
            needed |= {c for c in self.data.frame.columns
                       if any(f"[{c}]" in self.data.calculations[n][1]
                              for n, how in fields if how == "User")}
        order = [c for c in [*self.data.frame.columns, *self.data.calculations] if c in needed]
        dependencies = ("".join(self.data.column(c) for c in order)
                        + "".join(sorted(self.data.instance(*f)[1] for f in fields)))
        sort = (f"<sort class='computed' column='{self.ref(self.sort[0])}' "
                f"direction='{self.sort[2]}' using='{self.ref(self.sort[1])}' />"
                if self.sort else "")
        slices = "".join(f"<column>{self.ref((c, 'None'))}</column>" for c in filtered)
        slices = f"<slices>{slices}</slices>" if slices else ""
        encodings = "".join(
            f"<{tag} column='{self.ref(field)}' />"
            for tag, field in [("color", self.color), ("text", self.label),
                               *(("text", f) for f, _ in self.template or ()),
                               *(("lod", f) for f in self.lod),
                               *(("tooltip", f) for f in self.tooltip)] if field)
        line = ""
        if self.line_at is not None:
            axis = self.ref(next(f for f in (*self.rows, *self.cols) if f[1] in ("User", "Avg", "Sum")))
            line = (f"<reference-line axis-column='{axis}' enable-instant-analytics='true' formula='constant' id='refline0' "
                    f"label-type='none' scope='per-table' value='{self.line_at}' "
                    f"value-column='{axis}' z-order='1' />")
        if self.template:  # several numbers in one cell, one per line
            lines = "&#10;".join(f"&lt;{self.ref(f)}&gt; {words}" for f, words in self.template)
            custom = (f"<customized-label><formatted-text><run fontcolor='{INK}' fontsize='9'>"
                      f"{lines}</run></formatted-text></customized-label>")
        big = (f"<customized-label><formatted-text><run bold='true' fontcolor='{INK}' "
               f"fontsize='26'>&lt;{self.ref(self.label)}&gt;</run></formatted-text>"
               "</customized-label>") if self.big else custom if self.template else ""
        paint = "" if self.color else f"<format attr='mark-color' value='{self.paint}' />"
        labels = ("<format attr='mark-labels-show' value='true' />"
                  "<format attr='mark-labels-cull' value='true' />") if self.label or self.template else ""
        if self.markers:
            labels += "<format attr='mark-markers-mode' value='all' />"
        ranges = "".join(
            f"<encoding attr='space' class='0' field='{self.ref(f)}' field-type='quantitative' "
            f"max='{high}' min='{low}' range-type='fixed' scope='{scope}' type='space' />"
            for f, scope, low, high in self.ranges or ())
        for field, scope, title in self.axis or ():
            ranges += (f"<format attr='title' class='0' field='{self.ref(field)}' scope='{scope}' "
                       f"value={q(title)} />")
        rules = f"<style-rule element='axis'>{ranges}</style-rule>" if ranges else ""
        if self.wide:
            rules += (f"<style-rule element='header'><format attr='width' "
                      f"field='{self.ref(self.wide[0])}' value='{self.wide[1]}' /></style-rule>")
        rules += "".join(
            f"<style-rule element='worksheet'><format attr='display-field-labels' scope='{scope}' "
            "value='false' /></style-rule>" for scope in ("rows",))
        style = f"<style>{rules}</style>"

        def shelf(items) -> str:
            names = [self.ref(f) for f in items]
            return names[0] if len(names) == 1 else f"({' / '.join(names)})" if names else ""

        return (
            f"<worksheet name={q(self.name)}><layout-options><title><formatted-text>"
            f"<run bold='true' fontcolor='{INK}' fontsize='11'>{self.title.replace('&', '&amp;')}</run>"
            "</formatted-text></title></layout-options><table><view><datasources>"
            f"<datasource caption={q(self.data.name.replace('_', ' '))} name='{self.data.id}' />"
            f"</datasources><datasource-dependencies datasource='{self.data.id}'>{dependencies}"
            f"</datasource-dependencies>{self.filter_xml()}{sort}{slices}"
            f"<aggregation value='true' /></view>{style}<panes><pane><view>"
            f"<breakdown value='auto' /></view><mark class='{self.mark}' />"
            f"<encodings>{encodings}</encodings>{line}{big}<style><style-rule element='mark'>"
            f"{labels}{paint}</style-rule></style></pane></panes>"
            f"<rows>{shelf(self.rows)}</rows><cols>{shelf(self.cols)}</cols></table>"
            f"<simple-id uuid='{fixed_id('sheet', self.name)}' /></worksheet>")


SHARED = ("campaign_year", "history", "channel")
MONTH = ("period", "Month-Trunc")


def kpi(name: str, field: tuple[str, str]) -> Sheet:
    return Sheet(name, "campaign_monthly", name, mark="Text", label=field, shared=SHARED, big=True)


def monthly(name: str, field: tuple[str, str], mark: str, paint: str) -> Sheet:
    # The line restarts each year and shows its points, so months with no records stay visible.
    line = mark == "Line"
    return Sheet(name, "campaign_monthly", name, rows=[field], cols=[MONTH], mark=mark,
                 shared=SHARED, paint=paint, lod=[("campaign_year", "None")] if line else (), markers=line,
                 axis=[(MONTH, "cols", "")])


def by_history(name: str, field: tuple[str, str], paint: str) -> Sheet:
    return Sheet(name, "response_segments", name, rows=[("segment", "None")], cols=[field], label=field,
                 filters={"segment_type": ["Contact history"], "segment_year": [2010]}, paint=paint,
                 sort=(("segment", "None"), ("cps", "User"), "ASC"), axis=[(field, "cols", "")])


def plan_number(name: str, column: str, title: str = "") -> Sheet:
    """A headline number for the simple rule at the chosen list size."""
    return Sheet(name, "call_list_plan", title or name, mark="Text", label=(column, "Sum"), big=True,
                 filters={"approach": ["Simple rule"], "list_called": ["30%"]})


ORDER = ["Simple rule", "Model", "Random order"]
PLAN = SOURCES["call_list_plan"].frame
RANDOM_CALLS = PLAN.loc[PLAN["approach"] == "Random order", "calls_per_subscription"].iloc[0]
SHEETS = [
    kpi("Calls made", ("calls", "Sum")), kpi("Subscriptions won", ("subscriptions", "Sum")),
    kpi("Response rate", ("rate", "User")), kpi("Calls per subscription", ("cps", "User")),
    Sheet("By year", "campaign_monthly", "By year", rows=[("campaign_year", "None")], mark="Text",
          shared=SHARED, template=[(("calls", "Sum"), "calls"),
                                   (("subscriptions", "Sum"), "subscribed"),
                                   (("rate", "User"), "response"),
                                   (("cps", "User"), "calls each")],
          wide=(("campaign_year", "None"), 42)),
    monthly("Calls by month", ("calls", "Sum"), "Bar", GRAY),
    monthly("Subscriptions by month", ("subscriptions", "Sum"), "Bar", BLUE),
    monthly("Response rate by month", ("rate", "User"), "Line", ORANGE),
    Sheet("Same-month odds", "same_month_odds", "Who says yes more often, same month (1 = no difference)",
          rows=[("comparison", "None")], cols=[("month_odds_ratio", "Avg")], mark="Circle",
          color=("still_clear", "None"), label=("month_odds_ratio", "Avg"),
          tooltip=[("day_ci_low", "Avg"), ("day_ci_high", "Avg")],
          sort=(("comparison", "None"), ("month_odds_ratio", "Avg"), "DESC"), line_at=1,
          axis=[(("month_odds_ratio", "Avg"), "cols", "Odds ratio")], wide=(("comparison", "None"), 235)),
    by_history("Share of contacts", ("record_share", "Sum"), GRAY),
    by_history("Share of subscriptions", ("subscription_share", "Sum"), BLUE),
    by_history("Calls needed per subscription", ("cps", "User"), BLUE),
    Sheet("Repeat calls", "repeat_calls", "Yes per 100 calls, by call number (2009–2010)",
          rows=[("per100", "User")], cols=[("call_number", "None")], mark="Line",
          color=("history", "None"), label=("per100", "User"), filters={"year": [2009, 2010]}),
    plan_number("Contacts called", "people_called"),
    plan_number("Subscribers reached", "subscribers_reached"),
    plan_number("Subscribers missed", "subscribers_missed"),
    plan_number("More than random order", "extra_vs_random"),
    plan_number("Calls per yes", "calls_per_subscription",
                f"Calls per yes (random: {RANDOM_CALLS:.1f})"),
    Sheet("Reached by each order", "call_list_plan", "Subscribers reached by calling the same number of contacts",
          rows=[("approach", "None")], cols=[("subscribers_reached", "Sum")],
          color=("approach", "None"), label=("subscribers_reached", "Sum"),
          filters={"list_called": ["30%"]}, axis=[(("subscribers_reached", "Sum"), "cols", "Subscribers reached")],
          sort=(("approach", "None"), ("subscribers_reached", "Sum"), "DESC")),
    Sheet("Subscribers found", "targeting_gains", "Subscribers found as more of the list is called",
          rows=[("recall", "None")], cols=[("share_called", "None")], mark="Line",
          color=("approach", "None"), filters={"approach": ORDER}),
    Sheet("Lift by tenth", "targeting_deciles", "Lift by tenth of the list (1 = average)",
          rows=[("lift", "Sum")], cols=[("step", "None")], label=("lift", "Sum"),
          color=("approach", "None"), filters={"approach": ["Simple rule"]}, line_at=1),
    Sheet("Forecast check", "calibration", "Actual response was far above the model's forecast",
          rows=[("actual_rate", "None")], cols=[("mean_predicted", "None")], mark="Circle",
          ranges=[(("actual_rate", "None"), "rows", 0, 0.6),
                  (("mean_predicted", "None"), "cols", 0, 0.6)]),
]
BY_NAME = {sheet.name: sheet for sheet in SHEETS}


class Page:
    """A dashboard: title, caption, then charts and controls placed in percent."""

    def __init__(self, name, title, caption, charts, controls=(), notes=None):
        self.name, self.title, self.caption = name, title, caption
        self.charts, self.controls, self.notes = charts, controls, notes

    def xml(self) -> str:
        zones, number = [], 2

        def place(x, y, w, h, attributes, body=""):
            nonlocal number
            number += 1
            zones.append(f"<zone h='{int(h * 1000)}' id='{number}' w='{int(w * 1000)}' "
                         f"x='{int(x * 1000)}' y='{int(y * 1000)}' {attributes}>{body}</zone>")

        def text(content, size, color, bold="false"):
            return (f"<formatted-text><run bold='{bold}' fontcolor='{color}' fontsize='{size}'>"
                    f"{content.replace('&', '&amp;')}</run></formatted-text>")

        place(0, 0, 100, 6, "type='text'", text(self.title, 18, INK, "true"))
        # Buttons to the other pages: Tableau Public shows hidden charts as tabs, so tabs stay off.
        for position, page in enumerate(PAGES):
            here = page is self
            back, front = (INK, "#ffffff") if here else ("#e6e6e6", INK)
            place(position * 18, 6, 17.5, 4, "type='dashboard-object'", (
                f"<button action='tabdoc:goto-sheet window-id=&quot;{fixed_id('window', page.name)}&quot;' "
                f"button-type='text'><button-visual-state><caption>{page.name}</caption>"
                f"<button-caption-font-style fontcolor='{front}' fontsize='10' />"
                f"<format attr='background-color' value='{back}' />"
                "</button-visual-state></button>"))
        for name, x, y, w, h in self.charts:
            place(x, *self.below_buttons(y, h, w), f"name={q(name)} show-title='true'")
        for kind, name, column, mode, x, y, w, h in self.controls:
            sheet = BY_NAME[name]
            mode = f" mode='{mode}' show-all='false'" if mode else ""
            place(x, *self.below_buttons(y, h, w), f"name={q(name)} param='{sheet.ref((column, 'None'))}' type='{kind}'{mode}")
        if self.notes:
            heading, lines, *box = self.notes
            x, y, w, h = box
            place(x, *self.below_buttons(y, h, w), "type='text'", (
                f"<formatted-text><run bold='true' fontcolor='{INK}' fontsize='13'>{heading}&#10;</run>"
                f"<run fontcolor='{INK}' fontsize='10'>{'&#10;&#10;'.join(lines)}</run></formatted-text>"))
        place(0, 92, 100, 8, "type='text'", text(f"{self.caption} {SOURCE}", 9, MUTED))
        used = sorted({BY_NAME[c[0]].data.name for c in self.charts})
        sources = "".join(f"<datasource caption={q(n.replace('_', ' '))} name='{SOURCES[n].id}' />"
                          for n in used)
        dependencies = ""
        for source in used:
            columns = sorted({c[2] for c in self.controls if BY_NAME[c[1]].data.name == source})
            if columns:
                data = SOURCES[source]
                dependencies += (
                    f"<datasource-dependencies datasource='{data.id}'>"
                    + "".join(data.column(c) for c in columns)
                    + "".join(data.instance(c, "None")[1] for c in columns)
                    + "</datasource-dependencies>")
        return (f"<dashboard name={q(self.name)}><style /><size maxheight='800' maxwidth='1200' "
                f"minheight='800' minwidth='1200' /><datasources>{sources}</datasources>"
                f"{dependencies}<zones><zone h='100000' id='2' type='layout-basic' w='100000' "
                f"x='0' y='0'>{''.join(zones)}</zone></zones>"
                f"<simple-id uuid='{fixed_id('sheet', self.name)}' /></dashboard>")

    @staticmethod
    def below_buttons(y: float, h: float, w: float) -> tuple[float, float, float]:
        """Squeeze the space from 7 to 92% into 10.5 to 92%, leaving room for the buttons."""
        scale = (92 - 10.5) / (92 - 7)
        return 10.5 + (y - 7) * scale, w, h * scale

    def window(self, first: bool) -> str:
        views = "".join(f"<viewpoint name={q(c[0])}><zoom type='entire-view' /></viewpoint>"
                        for c in self.charts)
        return (f"<window class='dashboard'{' maximized=\"true\"' if first else ''} "
                f"name={q(self.name)}><viewpoints>{views}</viewpoints><active id='-1' />"
                f"<simple-id uuid='{fixed_id('window', self.name)}' /></window>")


PAGES = [
    Page("Executive Overview",
         "Response soared, but 2010 won about half of 2009's subscriptions",
         "Response rate = subscriptions ÷ contact records; one record can cover several calls. 2008 "
         "starts in May and 2010 ends in November. There are no records for September 2008, January "
         "and February 2009, or January and February 2010.",
         [("Calls made", 0, 7, 21, 14), ("Subscriptions won", 21, 7, 21, 14),
          ("Response rate", 42, 7, 21, 14), ("Calls per subscription", 63, 7, 21, 14),
          ("Calls by month", 0, 21, 84, 24), ("Subscriptions by month", 0, 45, 84, 23),
          ("Response rate by month", 0, 68, 84, 24), ("By year", 84, 55, 16, 37)],
         [("filter", "Calls by month", "campaign_year", "", 84, 7, 16, 18),
          ("filter", "Calls by month", "history", "", 84, 25, 16, 18),
          ("filter", "Calls by month", "channel", "", 84, 41, 16, 14)]),
    Page("Response Drivers",
         "Recent subscribers respond best, but they are a minority of contacts",
         "The bottom row compares groups within the chosen year. Odds ratios compare the same month; above 1 means "
         "more likely to subscribe. Every recent subscriber was last contacted within 27 days, so this does "
         "not cover people who subscribed longer ago. These are associations, not proof of cause.",
         [("Same-month odds", 0, 7, 50, 50), ("Repeat calls", 50, 7, 37, 50),
          ("Share of contacts", 0, 57, 29, 35), ("Share of subscriptions", 29, 57, 29, 35),
          ("Calls needed per subscription", 58, 57, 29, 35)],
         [("color", "Repeat calls", "history", "", 87, 7, 13, 18),
          ("color", "Same-month odds", "still_clear", "", 87, 25, 13, 14),
          ("filter", "Share of contacts", "segment_year", "radiolist", 87, 57, 13, 18)]),
    Page("Predictive Targeting",
         "Calling the best 30% of the list first reaches about 340 more subscribers than random order",
         "Numbers at the top are for the simple rule. Test period only: April 2009 to November 2010, 12,357 "
         "contacts, 3,034 subscribers. At 30%, the gain over random order is 342, with a 95% interval of about "
         "300 to 365. The rule was written after seeing all years, which favors it, so its "
         "true gain may be smaller. Call costs are not in the data, so profit is not shown.",
         [("Contacts called", 0, 7, 16, 14), ("Subscribers reached", 16, 7, 16, 14),
          ("Subscribers missed", 32, 7, 16, 14), ("More than random order", 48, 7, 16, 14),
          ("Calls per yes", 64, 7, 20, 14),
          ("Reached by each order", 0, 21, 42, 33), ("Subscribers found", 42, 21, 42, 33),
          ("Lift by tenth", 38, 54, 28, 38), ("Forecast check", 66, 54, 18, 38)],
         [("filter", "Contacts called", "list_called", "radiolist", 84, 7, 16, 14),
          ("color", "Subscribers found", "approach", "", 84, 21, 16, 14),
          ("filter", "Lift by tenth", "approach", "radiolist", 84, 54, 16, 18)],
         ("What to do", [
             "1. Call recent subscribers first, then new people, then past refusals. Within each group, call "
             "mobile numbers before landlines.",
             "2. Test allowing recent subscribers up to three calls instead of one. About 6 months.",
             "3. Test the calling order before a full rollout: call half of each month's list in this order and half in random "
             "order. That takes about 5 months at 2009 volumes, or 19 if the true gain is half as large.",
             "4. Use the simple rule. In 2010 its first 30% held 44.6% of subscribers. A model using the same "
             "data held 43.5%, and needs retraining."], 0, 54, 38, 38)),
]


def sheet_window(sheet: Sheet) -> str:
    edge = "".join(f"<strip size='31'><card type='{c}' /></strip>" for c in ("columns", "rows", "title"))
    # Hidden in the app. Tableau Public still lists hidden charts when its tabs are on.
    return (f"<window class='worksheet' hidden='true' name={q(sheet.name)}><cards><edge name='left'>"
            "<strip size='160'><card type='pages' /><card type='filters' /><card type='marks' />"
            f"</strip></edge><edge name='top'>{edge}</edge></cards>"
            f"<simple-id uuid='{fixed_id('window', sheet.name)}' /></window>")


def workbook() -> str:
    return (
        "<?xml version='1.0' encoding='utf-8' ?>\n"
        "<workbook source-build='0.0.0 (0000.0.0.0)' source-platform='mac' version='18.1' "
        "xmlns:user='http://www.tableausoftware.com/xml/user'>"
        # Newer features must be declared before they are used: page buttons and fixed page ids.
        "<document-format-change-manifest><BasicButtonObject /><BasicButtonObjectTextSupport />"
        "<SheetIdentifierTracking /><WindowsPersistSimpleIdentifiers />"
        "</document-format-change-manifest><preferences />"
        f"<datasources>{''.join(s.xml() for s in SOURCES.values())}</datasources>"
        f"<worksheets>{''.join(s.xml() for s in SHEETS)}</worksheets>"
        f"<dashboards>{''.join(p.xml() for p in PAGES)}</dashboards>"
        f"<windows>{''.join(p.window(i == 0) for i, p in enumerate(PAGES))}"
        f"{''.join(sheet_window(s) for s in SHEETS)}</windows></workbook>")


def write_extracts(folder: Path, sources: dict[str, Source]) -> None:
    """Convert each CSV to a Tableau extract."""
    types = {"integer": SqlType.big_int(), "real": SqlType.double(),
             "string": SqlType.text(), "date": SqlType.date()}
    table = TableName("Extract", "Extract")
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU,
                      parameters={"log_dir": str(folder)}) as hyper:
        for name, source in sources.items():
            frame = source.frame.copy()
            if "period" in frame:
                frame["period"] = pd.to_datetime(frame["period"]).dt.date
            definition = TableDefinition(table, [
                TableDefinition.Column(c, types[source.datatype(c)]) for c in frame.columns])
            with Connection(hyper.endpoint, folder / f"{name}.hyper",
                            CreateMode.CREATE_AND_REPLACE) as connection:
                connection.catalog.create_schema("Extract")
                connection.catalog.create_table(definition)
                with Inserter(connection, definition) as inserter:
                    frame = frame.astype(object).where(frame.notna(), None)
                    inserter.add_rows(frame.itertuples(index=False, name=None))
                    inserter.execute()


def main() -> None:
    with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("bank_marketing.twb", workbook())
        write_extracts(Path(folder), SOURCES)
        for name in SOURCES:
            package.write(Path(folder) / f"{name}.hyper", f"Data/exports/{name}.hyper")
    log.info("saved %s (%d charts, %d pages)", OUTPUT.relative_to(ROOT), len(SHEETS), len(PAGES))


if __name__ == "__main__":
    main()
