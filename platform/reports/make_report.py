"""Write the LakeCouncil services report (PBIR-Legacy report.json) next to its semantic model.

    python platform/reports/make_report.py

Four pages, all on sm_lakecouncil_services:
  1. Services Overview         - the headline: council tax collected, repairs on time, damp, and care invoiced.
  2. Homes & Wards             - repairs, damp and billing by ward and street; contractors against their targets.
  3. Exceptions                - the checks that catch a problem: homes billed wrongly, repairs closed with no
                                 contractor update, care invoiced after a package ended, humid homes with no case.
  4. Council Tax Reconciliation - billed to collected, band by band, as a waterfall.

No dates are written into titles: the period is whatever the data holds.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "rpt_lakecouncil_services.Report")

CT, BC, RJ, DR = "gold_fact_ct_account_monthly", "gold_property_billing_check", "gold_fact_repair_job", "gold_damp_risk"
CP, CI = "gold_fact_care_package_monthly", "gold_care_invoice_check"
D, P, W, K, V = "gold_dim_date", "gold_dim_property", "gold_dim_ward", "gold_dim_contractor", "gold_dim_provider"
ALIAS = {CT: "ct", BC: "bc", RJ: "rj", DR: "dr", CP: "cp", CI: "ci", D: "d", P: "p", W: "w", K: "k", V: "v"}
TEAL, AMBER, GREY, RED = "#0E7C86", "#D98E04", "#9AA5B1", "#C2410C"


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def _ref(entity):
    return {"Expression": {"SourceRef": {"Source": ALIAS[entity]}}}


def m(entity, name):
    return {"Measure": {**_ref(entity), "Property": name}, "Name": f"{entity}.{name}"}


def c(entity, name):
    return {"Column": {**_ref(entity), "Property": name}, "Name": f"{entity}.{name}"}


def qref(sel):
    return sel["Name"]


def visual(name, vtype, pos, roles, title=None, order_by=None, objects=None, renames=None, categorical=False):
    """roles: {role: [select, ...]}; every entity used is added to the query's From."""
    x, y, w, h, z = pos
    selects, entities = [], []
    for sels in roles.values():
        for s in sels:
            if s not in selects:
                selects.append(s)
            ent = s["Name"].split(".", 1)[0]
            if ent not in entities:
                entities.append(ent)
    pq = {"Version": 2, "From": [{"Name": ALIAS[e], "Entity": e, "Type": 0} for e in entities], "Select": selects}
    if order_by:
        ent, col, direction = order_by
        if ent not in entities:
            pq["From"].append({"Name": ALIAS[ent], "Entity": ent, "Type": 0})
        pq["OrderBy"] = [{"Direction": direction, "Expression": {"Column": {**_ref(ent), "Property": col}}}]
    vc = {}
    if title:
        vc["title"] = [{"properties": {"show": lit("true"), "text": lit(f"'{title}'")}}]
    single = {"visualType": vtype, "projections": {k: [{"queryRef": qref(s)} for s in v] for k, v in roles.items()},
              "prototypeQuery": pq, "vcObjects": vc}
    if vtype in ("columnChart", "clusteredColumnChart", "clusteredBarChart", "waterfallChart", "lineChart"):
        objects = {**(objects or {}),
                   "categoryAxis": [{"properties": {"showAxisTitle": lit("false"),
                                                    **({"axisType": lit("'Categorical'")} if categorical else {})}}],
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


def card(name, entity, measure, x, y, w, z, label):
    return visual(name, "card", (x, y, w, 96, z), {"Values": [m(entity, measure)]}, label, objects=CARD)


def slicer(name, entity, column, x, y, w, z, label):
    return visual(name, "slicer", (x, y, w, 76, z), {"Values": [c(entity, column)]}, label,
                  objects={"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                           "header": [{"properties": {"show": lit("false")}}],
                           "items": [{"properties": {"textSize": lit("9D")}}]})


def colors(*hexes):
    """Series colours in measure order (dataPoint per series)."""
    # The first colour is also the chart's default: a single-series chart ignores a series selector.
    first = {"properties": {"defaultColor": {"solid": {"color": lit(f"'{hexes[0][1]}'")}}}}
    return {"dataPoint": [first] + [{"properties": {"fill": {"solid": {"color": lit(f"'{h}'")}}},
                                     "selector": {"metadata": sel}} for sel, h in hexes]}


NOTE = "LakeCouncil, a fictional local council. Synthetic data, pounds."
DATE_RANGE = visual("fsd", "slicer", (430, 4, 316, 92, 24), {"Values": [c(D, "full_date")]}, "Dates",
                    objects={"data": [{"properties": {"mode": lit("'Between'")}}],
                             "header": [{"properties": {"show": lit("false")}}],
                             "date": [{"properties": {"textSize": lit("9D")}}],
                             "slider": [{"properties": {"show": lit("true")}}]})  # drag to set the range


def page_filters(prefix, *slicers):
    """The date range, then the page's own dimension slicers, across the top right."""
    out = []
    for v in (DATE_RANGE, *slicers):
        cfg = json.loads(v["config"])
        cfg["name"] = prefix + cfg["name"]
        out.append({**v, "config": json.dumps(cfg)})
    return out


def dims(*cols):
    """Dimension slicers, laid out left to right after the date range."""
    return [slicer(f"fs{i}", ent, col, 760 + i * 128, 12, 120, 20 + i, label) for i, (ent, col, label) in enumerate(cols)]


WARD, PRIORITY = (W, "ward_name", "Ward"), (RJ, "priority", "Priority")
CONTRACTOR, PROVIDER, BAND = (K, "contractor_name", "Contractor"), (V, "provider_name", "Care provider"), (CT, "band", "Band")

overview = [
    textbox("p0t", (24, 8, 396, 84, 0), ["Services Overview", NOTE + " Ward filters homes (repairs, damp, billing), not council tax accounts or care."]),
    *page_filters("p0", *dims(WARD, BAND, PROVIDER, PRIORITY)),
    card("p0c0", CT, "Council Tax Collection Rate", 24, 100, 236, 1, "Council tax collection rate"),
    card("p0c1", RJ, "Repairs Completed On Time Rate", 270, 100, 236, 2, "Repairs completed on time rate"),
    card("p0c2", DR, "Homes With Open Damp Cases", 516, 100, 236, 3, "Homes with open damp cases"),
    card("p0c3", CP, "Care Hours Invoiced But Not Delivered", 762, 100, 236, 4, "Care hours invoiced but not delivered"),
    card("p0c4", CP, "Care Cost", 1008, 100, 248, 5, "Care cost"),
    visual("p0month", "clusteredColumnChart", (24, 212, 760, 488, 6),
           {"Category": [c(D, "year_month")], "Y": [m(CT, "Council Tax Billed"), m(CT, "Council Tax Collected")]},
           "Council tax billed and collected, by month", order_by=(D, "year_month", 1), categorical=True,
           objects=colors((f"{CT}.Council Tax Billed", GREY), (f"{CT}.Council Tax Collected", TEAL)),
           renames={f"{CT}.Council Tax Billed": "Billed", f"{CT}.Council Tax Collected": "Collected"}),
    visual("p0prio", "clusteredBarChart", (800, 212, 456, 488, 7),
           {"Category": [c(RJ, "priority")], "Y": [m(RJ, "Repairs Completed On Time"), m(RJ, "Repairs Late")]},
           "Repairs completed, on time and late, by priority", order_by=(RJ, "priority", 1),
           objects=colors((f"{RJ}.Repairs Completed On Time", TEAL), (f"{RJ}.Repairs Late", AMBER)),
           renames={f"{RJ}.Repairs Completed On Time": "On time", f"{RJ}.Repairs Late": "Late"}),
]

homes = [
    textbox("p1t", (24, 8, 396, 112, 0), ["Homes & Wards",
                                          "Council homes by ward and street: repairs against target, damp, and billing. Contractors are measured on effective hours, after any pause the tenant agreed."]),
    *page_filters("p1", *dims(WARD, CONTRACTOR, PRIORITY)),
    visual("p1mx", "pivotTable", (24, 128, 760, 572, 1),
           {"Rows": [c(W, "ward_name"), c(P, "street_name")],
            "Values": [m(RJ, "Repairs Reported"), m(RJ, "Repairs Completed"), m(RJ, "Repairs Completed On Time Rate"),
                       m(RJ, "Average Repair Hours"), m(DR, "Homes With Open Damp Cases"), m(BC, "Occupied Not Billed")]},
           "Repairs, damp and billing by ward and street",
           renames={f"{RJ}.Repairs Reported": "Reported", f"{RJ}.Repairs Completed": "Completed",
                    f"{RJ}.Repairs Completed On Time Rate": "On time rate", f"{RJ}.Average Repair Hours": "Avg hours",
                    f"{DR}.Homes With Open Damp Cases": "Open damp", f"{BC}.Occupied Not Billed": "Not billed"}),
    visual("p1con", "clusteredBarChart", (800, 128, 456, 276, 2),
           {"Category": [c(K, "contractor_name")], "Y": [m(RJ, "Repairs Completed On Time Rate")]},
           "Repairs completed on time rate, by contractor", order_by=(K, "contractor_name", 1),
           objects=colors((f"{RJ}.Repairs Completed On Time Rate", TEAL))),
    visual("p1damp", "clusteredColumnChart", (800, 414, 456, 286, 3),
           {"Category": [c(DR, "risk_status")], "Y": [m(DR, "Homes Monitored")]},
           "Monitored homes by damp status", order_by=(DR, "risk_status", 1), categorical=True,
           objects=colors((f"{DR}.Homes Monitored", GREY))),
]

exceptions = [
    textbox("p2t", (24, 8, 396, 84, 0), ["Exceptions",
                                          "Each card is a check that found a problem. The table lists repairs, late ones first; the other two break the care and billing checks down."]),
    *page_filters("p2", *dims(WARD, CONTRACTOR, PROVIDER)),
    card("p2c0", BC, "Occupied Not Billed", 24, 100, 236, 1, "Occupied homes with no account"),
    card("p2c1", BC, "Billed Twice", 270, 100, 236, 2, "Homes with two accounts open"),
    card("p2c2", RJ, "Completed Without Contractor Update", 516, 100, 236, 3, "Repairs closed with no contractor update"),
    card("p2c3", CI, "Invoiced After Package Ended", 762, 100, 236, 4, "Care invoiced after the package ended"),
    card("p2c4", DR, "Humid Homes With No Case", 1008, 100, 248, 5, "Humid homes with no damp case"),
    visual("p2tbl", "tableEx", (24, 212, 760, 488, 6),
           {"Values": [c(RJ, "job_ref"), c(RJ, "priority"), c(K, "contractor_name"), c(RJ, "target_hours"),
                       c(RJ, "effective_hours"), c(RJ, "completed_on_time"), c(RJ, "has_contractor_completion")]},
           "Repairs, late first", order_by=(RJ, "completed_on_time", 1),
           renames={f"{RJ}.job_ref": "Job", f"{RJ}.priority": "Priority", f"{K}.contractor_name": "Contractor",
                    f"{RJ}.target_hours": "Target h", f"{RJ}.effective_hours": "Hours", f"{RJ}.completed_on_time": "On time",
                    f"{RJ}.has_contractor_completion": "Contractor update"}),
    visual("p2prov", "clusteredBarChart", (800, 212, 456, 236, 7),
           {"Category": [c(V, "provider_name")], "Y": [m(CI, "Invoice Lines Flagged")]},
           "Care invoice lines flagged, by provider", order_by=(V, "provider_name", 1),
           objects=colors((f"{CI}.Invoice Lines Flagged", AMBER))),
    visual("p2bill", "tableEx", (800, 458, 456, 242, 8), {"Values": [c(BC, "billing_status"), m(BC, "Properties")]},
           "Properties by billing status", order_by=(BC, "billing_status", 1),
           renames={f"{BC}.billing_status": "Billing status"}),
]

recon = [
    textbox("p3t", (24, 8, 396, 84, 0), ["Council Tax Reconciliation",
                                          "Billed less collected, band by band: the bars add up to the uncollected total. Net of discounts."]),
    *page_filters("p3", *dims(BAND)),
    card("p3c0", CT, "Council Tax Billed", 24, 100, 300, 1, "Council tax billed"),
    card("p3c1", CT, "Council Tax Collected", 340, 100, 300, 2, "Council tax collected"),
    card("p3c2", CT, "Council Tax Uncollected", 656, 100, 300, 3, "Uncollected"),
    card("p3c3", CT, "Council Tax Collection Rate", 972, 100, 284, 4, "Council tax collection rate"),
    visual("p3wf", "waterfallChart", (24, 212, 560, 488, 5), {"Category": [c(CT, "band")], "Y": [m(CT, "Council Tax Uncollected")]},
           "Uncollected council tax, band by band", order_by=(CT, "band", 1),
           objects={"labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1D")}}]}),
    visual("p3mx", "pivotTable", (600, 212, 656, 488, 6),
           {"Rows": [c(CT, "band")], "Values": [m(CT, "Council Tax Accounts"), m(CT, "Council Tax Billed"),
                                                 m(CT, "Council Tax Collected"), m(CT, "Council Tax Uncollected"),
                                                 m(CT, "Council Tax Collection Rate")]},
           "Billed and collected by band",
           renames={f"{CT}.Council Tax Accounts": "Accounts", f"{CT}.Council Tax Billed": "Billed",
                    f"{CT}.Council Tax Collected": "Collected", f"{CT}.Council Tax Uncollected": "Uncollected",
                    f"{CT}.Council Tax Collection Rate": "Rate"}),
]


def section(name, display, visuals):
    return {"name": name, "displayName": display, "width": 1280, "height": 720, "config": json.dumps({"visibility": 0}),
            "displayOption": 1, "filters": "[]", "visualContainers": visuals}


report = {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/1.0.0/schema.json",
    "config": json.dumps({"version": "5.43", "themeCollection": {"baseTheme": {"name": "CY24SU10"}},
                          # Selecting a bar FILTERS the other visuals; highlighting faded every column to
                          # nothing for a category without the offer, so it looked as if nothing reacted.
                          "settings": {"defaultFilterActionIsDataFilter": True}}),
    "layoutOptimization": 0,
    "sections": [section("page00", "Services Overview", overview), section("page01", "Homes & Wards", homes),
                 section("page02", "Exceptions", exceptions), section("page03", "Council Tax Reconciliation", recon)],
}

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)
with open(os.path.join(OUT, "definition.pbir"), "w", encoding="utf-8") as f:
    json.dump({"version": "4.0", "datasetReference": {"byPath": {"path": "../sm_lakecouncil_services.SemanticModel"}}}, f, indent=2)
with open(os.path.join(OUT, ".platform"), "w", encoding="utf-8") as f:
    json.dump({"$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
               "metadata": {"type": "Report", "displayName": "rpt_lakecouncil_services"},
               "config": {"version": "2.0", "logicalId": "11e5df3d-e664-5bd6-bdcf-a508b9e47e8c"}}, f, indent=2)
print("written", OUT)
