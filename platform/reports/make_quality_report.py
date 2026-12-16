"""Write the LakeCouncil data quality model and report: sm_lakecouncil_quality and rpt_lakecouncil_quality.

    python platform/reports/make_quality_report.py

Unlike the services model, this one does not read the lakehouse. It reads LakeLogic's quality results API
(GET /api/v1/operations/quality-results): one row per rule per check, with names, counts and times only, never a
value from the data. It is imported, one day per call (the API returns at most 5,000 checks a call; a day of this
blueprint is about 230), for the last DaysBack days.

Three settings, all model parameters:
  LakeLogicUrl     the LakeLogic address, such as https://app.lakelogic.io
  LakeLogicApiKey  an API key with "Quality results read" (Settings, API keys). Kept in the model, never in this repo.
  DaysBack         how many days of history to read (default 60)
In the Power BI service, set the data source credential to Anonymous: the key travels in the X-API-Key header.

Three pages:
  1. Data Quality           pass rate over time, issues found today by dataset, failing checks by owner.
  2. Inspection Readiness   the housing assurance checks over time: homes with no current condition survey, overdue
                            fire safety actions, actions closed without evidence, high risk actions with no owner.
  3. Checks                 every check on the latest day, failing first.
"""
import json
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
SM = os.path.join(HERE, "sm_lakecouncil_quality.SemanticModel")
RPT = os.path.join(HERE, "rpt_lakecouncil_quality.Report")
Q = "quality_results"
ALIAS = {Q: "q"}
TEAL, AMBER, GREY, RED = "#0E7C86", "#D98E04", "#9AA5B1", "#C2410C"


def tag(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"lakecouncil/sm_lakecouncil_quality/{name}"))


# ── the semantic model (TMDL) ──────────────────────────────────────────────────────────────────
COLUMNS = [  # name, dataType, description
    ("check_id", "string", "One check: a pipeline run or a scheduled rule check."),
    ("checked_at", "dateTime", "When the check ran (UTC)."),
    ("check_date", "dateTime", "The day the check ran."),
    ("origin", "string", "pipeline (a run) or check (a scheduled rule check)."),
    ("environment", "string", "Environment the check ran in."),
    ("domain", "string", "Business domain of the dataset."),
    ("system", "string", "Source system of the dataset."),
    ("layer", "string", "bronze, silver or gold."),
    ("dataset", "string", "The table checked."),
    ("title", "string", "The dataset's title."),
    ("owner", "string", "Who answers for the dataset."),
    ("rule", "string", "The rule checked."),
    ("rule_type", "string", "row (each row checked) or dataset (the table as a whole)."),
    ("dimension", "string", "Quality dimension: completeness, validity, consistency, accuracy, uniqueness."),
    ("severity", "string", "The rule's severity today."),
    ("result", "string", "passed, failed or not_evaluated."),
    ("failed_rows", "int64", "Rows that failed a row rule."),
    ("rows_evaluated", "int64", "Rows a row rule checked."),
    ("measured", "double", "The number the check counted: failing rows, or a dataset rule's figure (for example overdue actions)."),
]
HIDDEN = {"check_id", "checked_at"}


def latest_sum(rule):
    return ("VAR d = CALCULATE(MAX(quality_results[check_date]), ALL(quality_results)) RETURN "
            f"CALCULATE(SUM(quality_results[measured]), quality_results[rule] = \"{rule}\", quality_results[check_date] = d)")


MEASURES = [  # name, DAX, format, description
    ("Checks Run", "COUNTROWS(quality_results)", "#,0", "Rule checks run."),
    ("Checks Passed", "CALCULATE(COUNTROWS(quality_results), quality_results[result] = \"passed\")", "#,0", "Rule checks that passed."),
    ("Checks Failed", "CALCULATE(COUNTROWS(quality_results), quality_results[result] = \"failed\")", "#,0", "Rule checks that failed."),
    ("Pass Rate", "DIVIDE([Checks Passed], [Checks Passed] + [Checks Failed])", "0.0%",
     "Passed out of passed and failed. A check that was not evaluated counts as neither: unmeasured is not a pass."),
    ("Latest Check Date", "MAX(quality_results[check_date])", "d mmm yyyy", "The latest day with a check."),
    ("Issues Found", "CALCULATE(SUM(quality_results[measured]), quality_results[result] = \"failed\")", "#,0",
     "Rows or records the failing checks counted."),
    ("Issues On Latest Day",
     "VAR d = CALCULATE(MAX(quality_results[check_date]), ALL(quality_results)) RETURN "
     "CALCULATE(SUM(quality_results[measured]), quality_results[result] = \"failed\", quality_results[check_date] = d)",
     "#,0", "Rows or records the failing checks counted on the latest day."),
    ("Checks Failing On Latest Day",
     "VAR d = CALCULATE(MAX(quality_results[check_date]), ALL(quality_results)) RETURN "
     "CALCULATE(COUNTROWS(quality_results), quality_results[result] = \"failed\", quality_results[check_date] = d)",
     "#,0", "Rule checks that failed on the latest day."),
    ("Homes Without Current Survey", "CALCULATE(SUM(quality_results[measured]), quality_results[rule] = \"no_current_survey\")",
     "#,0", "Council homes with no stock condition survey in the last five years."),
    ("Overdue Fire Actions", "CALCULATE(SUM(quality_results[measured]), quality_results[rule] = \"overdue_actions\")",
     "#,0", "Fire safety remedial actions still open after their due date."),
    ("Actions Closed Without Evidence", "CALCULATE(SUM(quality_results[measured]), quality_results[rule] = \"closed_without_evidence\")",
     "#,0", "Fire safety actions closed with no completion evidence."),
    ("High Risk Actions Without Owner", "CALCULATE(SUM(quality_results[measured]), quality_results[rule] = \"high_risk_without_owner\")",
     "#,0", "Open high risk fire safety actions with no one responsible."),
    ("Homes Without Current Survey Today", latest_sum("no_current_survey"), "#,0", "On the latest day."),
    ("Overdue Fire Actions Today", latest_sum("overdue_actions"), "#,0", "On the latest day."),
    ("Actions Closed Without Evidence Today", latest_sum("closed_without_evidence"), "#,0", "On the latest day."),
    ("High Risk Actions Without Owner Today", latest_sum("high_risk_without_owner"), "#,0", "On the latest day."),
]

M_SOURCE = """let
				Today = Date.From(DateTime.LocalNow()),
				Days = List.Dates(Date.AddDays(Today, -(DaysBack - 1)), DaysBack, #duration(1, 0, 0, 0)),
				ReadDay = (d as date) as table =>
					let
						Day = Date.ToText(d, "yyyy-MM-dd"),
						Csv = Web.Contents(LakeLogicUrl, [
							RelativePath = "api/v1/operations/quality-results",
							Query = [since = Day, until = Day, format = "csv"],
							Headers = [#"X-API-Key" = LakeLogicApiKey]]),
						Rows = Table.PromoteHeaders(Csv.Document(Csv, [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]), [PromoteAllScalars = true])
					in
						Rows,
				Combined = Table.Combine(List.Transform(Days, ReadDay)),
				Typed = Table.TransformColumnTypes(Combined, {
					{"checked_at", type datetimezone}, {"failed_rows", Int64.Type}, {"rows_evaluated", Int64.Type}, {"measured", type number}}, "en-GB"),
				Utc = Table.TransformColumns(Typed, {{"checked_at", each DateTimeZone.RemoveZone(DateTimeZone.ToUtc(_)), type datetime}}),
				WithDay = Table.AddColumn(Utc, "check_date", each DateTime.From(DateTime.Date([checked_at])), type datetime)
			in
				WithDay"""


def tmdl_table():
    out = [f"/// One row per rule per check, from LakeLogic's quality results API. Names, counts and times only.",
           f"table {Q}", f"\tlineageTag: {tag(Q)}", ""]
    for name, dax, fmt, desc in MEASURES:
        out += [f"\t/// {desc}", f"\tmeasure '{name}' = {dax}", f"\t\tformatString: {fmt}", f"\t\tlineageTag: {tag('m:' + name)}", ""]
    for name, dtype, desc in COLUMNS:
        out += [f"\t/// {desc}", f"\tcolumn {name}", f"\t\tdataType: {dtype}", f"\t\tsourceColumn: {name}",
                "\t\tsummarizeBy: none", f"\t\tlineageTag: {tag('c:' + name)}"]
        if dtype == "dateTime":
            out.append("\t\tformatString: d mmm yyyy" if name == "check_date" else "\t\tformatString: General Date")
        if name in HIDDEN:
            out.append("\t\tisHidden")
        out.append("")
    out += [f"\tpartition {Q} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t" + M_SOURCE, ""]
    return "\n".join(out)


EXPRESSIONS = f'''expression LakeLogicUrl = "https://app.lakelogic.io" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
	lineageTag: {tag("p:url")}
	annotation PBI_ResultType = Text

expression LakeLogicApiKey = "PASTE_A_QUALITY_RESULTS_READ_KEY" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
	lineageTag: {tag("p:key")}
	annotation PBI_ResultType = Text

expression DaysBack = 60 meta [IsParameterQuery=true, Type="Number", IsParameterQueryRequired=true]
	lineageTag: {tag("p:days")}
	annotation PBI_ResultType = Number
'''


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


write(os.path.join(SM, "definition.pbism"), json.dumps({"version": "4.0", "settings": {}}, indent=2))
write(os.path.join(SM, "definition", "database.tmdl"), "database\n\tcompatibilityLevel: 1604\n")
write(os.path.join(SM, "definition", "model.tmdl"),
      "model Model\n\tculture: en-GB\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\nref table quality_results\n")
write(os.path.join(SM, "definition", "expressions.tmdl"), EXPRESSIONS)
write(os.path.join(SM, "definition", "tables", f"{Q}.tmdl"), tmdl_table())
write(os.path.join(SM, ".platform"), json.dumps({
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "SemanticModel", "displayName": "sm_lakecouncil_quality"},
    "config": {"version": "2.0", "logicalId": tag("item:sm")}}, indent=2))


# ── the report (PBIR-Legacy report.json), same helpers as make_report.py ─────────────────────
def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def _ref(entity):
    return {"Expression": {"SourceRef": {"Source": ALIAS[entity]}}}


def m(name):
    return {"Measure": {**_ref(Q), "Property": name}, "Name": f"{Q}.{name}"}


def c(name):
    return {"Column": {**_ref(Q), "Property": name}, "Name": f"{Q}.{name}"}


def visual(name, vtype, pos, roles, title=None, order_by=None, objects=None, renames=None):
    x, y, w, h, z = pos
    selects = []
    for sels in roles.values():
        for s in sels:
            if s not in selects:
                selects.append(s)
    pq = {"Version": 2, "From": [{"Name": "q", "Entity": Q, "Type": 0}], "Select": selects}
    if order_by:
        kind, prop, direction = order_by
        expr = {"Measure": {**_ref(Q), "Property": prop}} if kind == "measure" else {"Column": {**_ref(Q), "Property": prop}}
        pq["OrderBy"] = [{"Direction": direction, "Expression": expr}]
    vc = {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{title}'")}}]} if title else {}
    single = {"visualType": vtype, "projections": {k: [{"queryRef": s["Name"]} for s in v] for k, v in roles.items()},
              "prototypeQuery": pq, "vcObjects": vc}
    if vtype in ("lineChart", "clusteredBarChart", "clusteredColumnChart"):
        objects = {**(objects or {}), "categoryAxis": [{"properties": {"showAxisTitle": lit("false")}}],
                   "valueAxis": [{"properties": {"showAxisTitle": lit("false")}}]}
    if objects:
        single["objects"] = objects
    if renames:
        single["columnProperties"] = {k: {"displayName": v} for k, v in renames.items()}
    cfg = {"name": name, "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h}}], "singleVisual": single}
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg)}


def textbox(name, pos, lines):
    x, y, w, h, z = pos
    paras = [{"textRuns": [{"value": ln, "textStyle": {"fontWeight": "bold", "fontSize": "14pt"} if i == 0 else {"fontSize": "10pt"}}]}
             for i, ln in enumerate(lines)]
    cfg = {"name": name, "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h}}],
           "singleVisual": {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paras}}]}}}
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg)}


CARD = {"labels": [{"properties": {"labelDisplayUnits": lit("1D"), "fontSize": lit("22D")}}],
        "categoryLabels": [{"properties": {"show": lit("false")}}]}


def card(name, measure, x, y, w, z, label):
    return visual(name, "card", (x, y, w, 96, z), {"Values": [m(measure)]}, label, objects=CARD)


def slicer(name, column, x, y, w, z, label):
    return visual(name, "slicer", (x, y, w, 76, z), {"Values": [c(column)]}, label,
                  objects={"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                           "header": [{"properties": {"show": lit("false")}}]})


def colors(*pairs):
    first = {"properties": {"defaultColor": {"solid": {"color": lit(f"'{pairs[0][1]}'")}}}}
    return {"dataPoint": [first] + [{"properties": {"fill": {"solid": {"color": lit(f"'{h}'")}}},
                                     "selector": {"metadata": sel}} for sel, h in pairs]}


NOTE = "LakeCouncil, a fictional council. Synthetic data. Read from LakeLogic's quality results."
FILTERS = lambda p: [slicer(f"{p}d", "domain", 760, 12, 160, 20, "Domain"), slicer(f"{p}s", "system", 930, 12, 160, 21, "System"),
                     slicer(f"{p}o", "owner", 1100, 12, 156, 22, "Owner")]

quality = [
    textbox("p0t", (24, 8, 700, 84, 0), ["Data Quality", NOTE]),
    *FILTERS("p0"),
    card("p0c0", "Pass Rate", 24, 100, 300, 1, "Checks passed"),
    card("p0c1", "Checks Failing On Latest Day", 340, 100, 300, 2, "Checks failing today"),
    card("p0c2", "Issues On Latest Day", 656, 100, 300, 3, "Records flagged today"),
    card("p0c3", "Latest Check Date", 972, 100, 284, 4, "Latest check"),
    visual("p0trend", "lineChart", (24, 212, 760, 488, 5), {"Category": [c("check_date")], "Y": [m("Pass Rate")]},
           "Checks passed, by day", order_by=("column", "check_date", 1), objects=colors((f"{Q}.Pass Rate", TEAL))),
    visual("p0ds", "clusteredBarChart", (800, 212, 456, 236, 6), {"Category": [c("dataset")], "Y": [m("Issues On Latest Day")]},
           "Records flagged today, by dataset", order_by=("measure", "Issues On Latest Day", 2),
           objects=colors((f"{Q}.Issues On Latest Day", AMBER))),
    visual("p0own", "tableEx", (800, 458, 456, 242, 7),
           {"Values": [c("owner"), m("Checks Failing On Latest Day"), m("Pass Rate")]},
           "By owner", order_by=("measure", "Checks Failing On Latest Day", 2),
           renames={f"{Q}.owner": "Owner", f"{Q}.Checks Failing On Latest Day": "Failing today", f"{Q}.Pass Rate": "Passed"}),
]

readiness = [
    textbox("p1t", (24, 8, 700, 84, 0), ["Inspection Readiness",
                                         "Do we know the condition of every home, and are fire safety actions done on time and evidenced? "
                                         "Each line is a daily check; a falling line is the backlog clearing."]),
    card("p1c0", "Homes Without Current Survey Today", 24, 100, 300, 1, "Homes with no current survey"),
    card("p1c1", "Overdue Fire Actions Today", 340, 100, 300, 2, "Fire actions overdue"),
    card("p1c2", "Actions Closed Without Evidence Today", 656, 100, 300, 3, "Closed without evidence"),
    card("p1c3", "High Risk Actions Without Owner Today", 972, 100, 284, 4, "High risk, no owner"),
    visual("p1trend", "lineChart", (24, 212, 1232, 488, 5),
           {"Category": [c("check_date")], "Y": [m("Homes Without Current Survey"), m("Overdue Fire Actions"),
                                               m("Actions Closed Without Evidence"), m("High Risk Actions Without Owner")]},
           "The housing assurance backlog, by day", order_by=("column", "check_date", 1),
           objects=colors((f"{Q}.Homes Without Current Survey", TEAL), (f"{Q}.Overdue Fire Actions", RED),
                          (f"{Q}.Actions Closed Without Evidence", AMBER), (f"{Q}.High Risk Actions Without Owner", GREY)),
           renames={f"{Q}.Homes Without Current Survey": "No current survey", f"{Q}.Overdue Fire Actions": "Overdue actions",
                    f"{Q}.Actions Closed Without Evidence": "Closed without evidence",
                    f"{Q}.High Risk Actions Without Owner": "High risk, no owner"}),
]

checks = [
    textbox("p2t", (24, 8, 700, 84, 0), ["Checks", "Every rule checked, failing first. Measured is the number the check counted."]),
    *FILTERS("p2"),
    visual("p2tbl", "tableEx", (24, 100, 1232, 600, 1),
           {"Values": [c("check_date"), c("domain"), c("system"), c("dataset"), c("rule"), c("dimension"), c("severity"),
                       c("result"), c("measured"), c("owner")]},
           "Rule checks", order_by=("column", "result", 1),
           renames={f"{Q}.check_date": "Day", f"{Q}.domain": "Domain", f"{Q}.system": "System", f"{Q}.dataset": "Dataset",
                    f"{Q}.rule": "Rule", f"{Q}.dimension": "Dimension", f"{Q}.severity": "Severity", f"{Q}.result": "Result",
                    f"{Q}.measured": "Measured", f"{Q}.owner": "Owner"}),
]


def section(name, display, visuals):
    return {"name": name, "displayName": display, "width": 1280, "height": 720, "config": json.dumps({"visibility": 0}),
            "displayOption": 1, "filters": "[]", "visualContainers": visuals}


report = {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/1.0.0/schema.json",
    "config": json.dumps({"version": "5.43", "themeCollection": {"baseTheme": {"name": "CY24SU10"}},
                          "settings": {"defaultFilterActionIsDataFilter": True}}),
    "layoutOptimization": 0,
    "sections": [section("page00", "Data Quality", quality), section("page01", "Inspection Readiness", readiness),
                 section("page02", "Checks", checks)],
}
write(os.path.join(RPT, "report.json"), json.dumps(report, indent=2, ensure_ascii=False))
write(os.path.join(RPT, "definition.pbir"),
      json.dumps({"version": "4.0", "datasetReference": {"byPath": {"path": "../sm_lakecouncil_quality.SemanticModel"}}}, indent=2))
write(os.path.join(RPT, ".platform"), json.dumps({
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "Report", "displayName": "rpt_lakecouncil_quality"},
    "config": {"version": "2.0", "logicalId": tag("item:rpt")}}, indent=2))
print("written", SM, RPT)
