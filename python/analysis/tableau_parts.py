"""The building blocks of a Tableau workbook: data sources, charts and extracts.

A .twbx file is a zip holding one XML workbook and its data files. Tableau Public accepts only
its own extract format (.hyper), so each table is converted first. build_workbook.py puts the
pieces together.
"""

import logging
import uuid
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
INK = "#191919"
SOURCE = "Source: Moro, Rita & Cortez (2014), UCI Bank Marketing, CC BY 4.0."
INTEGER, RATE, DECIMAL = "n#,##0;-#,##0", "p0.0%", "n#,##0.0;-#,##0.0"
TWO_DECIMALS = "n#,##0.00;-#,##0.00"

# Filters that move every chart built from the same table: (table, field) -> Tableau's group number.
# A shared filter needs a field name no other table filters on. Otherwise Tableau saves one filter
# across all those tables, and on Tableau Public it then moves only one chart.
SHARED_FILTERS = {("campaign_monthly", "campaign_year"): 11, ("campaign_monthly", "history"): 12,
                  ("campaign_monthly", "channel"): 13, ("groups", "group_year"): 16,
                  ("dots", "list_called"): 17}

DIMENSIONS = {"campaign_year", "group_year", "year_label", "period", "history", "channel", "call_number",
              "comparison", "bound", "list_called", "tenth", "group", "order", "dot", "dot_row", "dot_column",
              "group_light", "group_dark", "dot_light", "dot_dark", "range_light", "range_dark"}
CONTINUOUS = {"bound"}
CAPTIONS = {"campaign_year": "Year", "group_year": "Year", "history": "Contact history",
            "channel": "Phone type", "group": "Contact history", "call_number": "Call number",
            "list_called": "Share of the list called", "tenth": "Tenth of the list",
            "odds": "Odds of a yes", "calls_each": "Calls per subscription",
            "day_ci_low": "95% interval, low", "day_ci_high": "95% interval, high"}
FORMATS = {**dict.fromkeys(["calls", "subscriptions", "records", "found", "reached"], INTEGER),
           **dict.fromkeys(["day_ci_low", "day_ci_high"], TWO_DECIMALS),
           **dict.fromkeys(["calls_each", "shown"], DECIMAL), "odds": 'n"   "0.0"x"'}
COLORS = {}  # one palette per field, filled in by build_workbook.py
PREFIX = {"None": "none", "Sum": "sum", "Avg": "avg", "User": "usr", "Month-Trunc": "tmn"}


def q(text) -> str:
    return quoteattr(str(text))


class Source:
    """One table as a Tableau data source. Calculated fields: name -> (caption, formula, format)."""

    def __init__(self, name: str, frame: pd.DataFrame, calculations=None):
        self.name, self.id, self.frame = name, f"federated.{name}", frame
        self.calculations = calculations or {}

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


def fixed_id(kind: str, name: str) -> str:
    """A repeatable id for a sheet or its window, so page buttons know where to go."""
    return "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, f"{kind}/{name}")).upper() + "}"


class Sheet:
    """One chart. Fields are (column, how) pairs."""

    def __init__(self, name, source, title="", rows=(), cols=(), mark="Bar", color=None,
                 label=None, lod=(), tooltip=(), filters=None, shared=(), sort=None, line_at=None,
                 paint=INK, big=False, ranges=None, template=None, axis=None,
                 wide=None, markers=False):
        self.__dict__.update({k: v for k, v in locals().items() if k != "self"})
        self.data = source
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


def sheet_window(sheet: Sheet) -> str:
    edge = "".join(f"<strip size='31'><card type='{c}' /></strip>" for c in ("columns", "rows", "title"))
    # Hidden in the app. Tableau Public still lists hidden charts when its tabs are on.
    return (f"<window class='worksheet' hidden='true' name={q(sheet.name)}><cards><edge name='left'>"
            "<strip size='160'><card type='pages' /><card type='filters' /><card type='marks' />"
            f"</strip></edge><edge name='top'>{edge}</edge></cards>"
            f"<simple-id uuid='{fixed_id('window', sheet.name)}' /></window>")


def write_extracts(folder: Path, sources: dict[str, Source]) -> None:
    """Convert each table to a Tableau extract."""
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
