"""Additional borough exercises for the October–November 2026 council snapshot."""
from decimal import Decimal

from .window import S


def add_borough(writer, landed, start, end, props, occupied, payments):
    def emit(dataset, columns, rows):
        domain, system, name = dataset.split("/")
        path = landed(domain, system, name, end, name + ".csv")
        writer.csv(path, columns.split(), rows)

    suppliers = {name: f"ORG-{i:04}" for i, name in enumerate(sorted({r[1] for r in payments}))}
    emit("finance/procurement/supplier", "supplier_id supplier_name", [(v, k) for k, v in suppliers.items()])
    orders, invoices, totals = [], [], {}
    for i, (_, name, service, _, amount, _, order) in enumerate(payments):
        value = Decimal(str(amount))
        totals[service] = totals.get(service, Decimal(0)) + value
        orders.append([order, suppliers[name], service, (value / 2).quantize(Decimal("0.01")) if i == 1 else value])
        invoices.append([f"INV-{i}", suppliers[name], f"REF-{i}", order, value])
    invoices.append(["INV-REPEAT", *invoices[0][1:]])
    emit("finance/procurement/purchase_order", "order_id supplier_id service_code authorised_gbp", orders)
    emit("finance/procurement/invoice", "invoice_id supplier_id supplier_ref order_id invoice_gbp", invoices)
    emit("finance/procurement/budget", "budget_id service_code from_date to_date budget_gbp",
         [(f"B-{k}", k, start, end, v + (100 if k != "HSG" else -100)) for k, v in totals.items()])

    # The generator creates a household roster per occupied home. Use that roster,
    # never infer membership from shared addresses in a production pipeline.
    members = [(f"M-{p['resident_id']}", f"HH-{i}", p["resident_id"], uprn, start, None)
               for i, (uprn, group) in enumerate(occupied.items()) for p in group]
    members.append(("M-OLD", "HH-0", members[0][2], members[-1][3], f"{S('2026-08-01')}", f"{S('2026-09-30')}"))
    emit("residents/household_register/membership", "member_id household_id resident_id uprn valid_from valid_to", members)
    emit("housing/housing_options/placement", "placement_id household_id supplier_id start_date end_date nightly_gbp",
         [("PL1", "HH-0", "HOME-1", f"{S('2026-09-28')}", f"{S('2026-10-01')}", 85)])
    emit("housing/housing_options/night_charge", "charge_id placement_id night_date charge_gbp",
         [("N1", "PL1", f"{S('2026-09-30')}", 85), ("N2", "PL1", f"{S('2026-10-01')}", 85)])
    emit("asset_management/asset_track/asset", "asset_id building_id asset_type commissioned_on",
         [("L1", "BLOCK1", "lift", f"{S('2020-01-01')}"), ("L2", "BLOCK1", "lift", f"{S('2021-01-01')}"),
          ("H1", "BLOCK2", "heating", f"{S('2022-02-01')}")])
    emit("asset_management/asset_track/inspection", "inspection_id asset_id checked_on expires_on outcome",
         [("I1", "L1", f"{S('2025-10-01')}", f"{S('2026-10-01')}", "pass"), ("I2", "L2", f"{S('2025-06-01')}", f"{S('2026-06-01')}", "pass"),
          ("I3", "L2", f"{S('2026-05-31')}", f"{S('2027-05-31')}", "pass")])
    businesses = [(f"F{i}", p["uprn"], f"OP{i}", start)
                  for i, p in enumerate(p for p in props if not p["residential"])]
    # The catering supplier also runs the first food premises under a different ID.
    roles = [(f"S-{sid}", sid, sid, "supplier") for sid in suppliers.values()]
    roles.append(("TEMP-1", "ORG-HOME", "HOME-1", "accommodation"))
    roles.extend((f"OP-{op}", suppliers.get("Rushmere Catering Ltd", "ORG-FOOD") if i == 0 else f"ORG-{op}", op, "operator")
                 for i, (_, _, op, _) in enumerate(businesses))
    emit("finance/procurement/organisation_role", "role_id organisation_id local_ref role_type", roles)
    flats = [p["uprn"] for p in props if p["type"] == "flat"]
    emit("asset_management/asset_track/building", "building_id estate_id", [("BLOCK1", "EST1"), ("BLOCK2", "EST1")])
    emit("asset_management/asset_track/building_unit", "unit_id building_id uprn",
         [(f"UNIT{i}", f"BLOCK{i % 2 + 1}", u) for i, u in enumerate(flats[:12])])
    emit("regulatory_services/civic_licence/premises", "premises_id uprn operator_id opened_on", businesses)
    emit("regulatory_services/civic_licence/inspection", "inspection_id premises_id inspected_on follow_up_due resolved_on",
         [("FOOD1", "F0", start, f"{S('2026-10-20')}", None), ("FOOD2", "F1", start, f"{S('2026-10-20')}", f"{S('2026-10-18')}")])
    emit("revenues/business_rates/rate_account", "rate_account_id uprn operator_id liable_from liable_to",
         [(f"RA-{key}", uprn, op, start, None) for key, uprn, op, _ in businesses[1:]])
    for dataset, keys, location in [
        ("infrastructure/road_watch/defect", "defect_id street_code", props[0]["street"]),
        ("planning/planning_cases/application", "application_id uprn", props[0]["uprn"]),
        ("corporate_services/info_request/request", "request_id service_code", "HSG"),
    ]:
        emit(dataset, keys + " opened_on target_on completed_on",
             [("C1", location, start, f"{S('2026-11-01')}", None), ("C2", location, start, end, end),
              ("C3", location, start, f"{S('2026-10-31')}", end)])
    wards = sorted({p["ward"] for p in props})
    emit("public_health/health_insight/ward_indicator", "observation_id ward_code period_month participants eligible",
         [(f"W{i}", w, S("2026-11-01"), 3 if i == 0 else 28, 100) for i, w in enumerate(wards)])
    emit("workforce/people_hub/employment", "employment_id employee_ref started_on ended_on",
         [("E1", "EMP1", start, f"{S('2026-10-31')}"), ("E2", "EMP2", start, None)])
    emit("workforce/people_hub/pay_line", "line_id employment_id earned_on amount_gbp",
         [("P1", "E1", end, 150), ("P2", "E2", end, 150)])
    return {"duplicate_reference": orders[0][0], "above_authority": orders[1][0],
            "outside_placement": "N2", "expired": "L1", "missing_certificate": "H1",
            "no_account_found": "F0", "withheld": "W0", "outside_employment": "P1"}

