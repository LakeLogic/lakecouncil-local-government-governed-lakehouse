"""Education, parking, children's social care, emergency response, and the second records person matching has to find.

Called by generate() after every other source is written. It draws from its own random stream, so the files written
before it keep the same bytes for the same seed. Children are held by reference only: no child is ever named.
"""
from __future__ import annotations

import random
from collections import defaultdict
from datetime import date, datetime, timedelta
from xml.sax.saxutils import escape

from .window import D, S, monday_on_or_after

SCHOOLS = [("SCH-01", "Kestrel Reach Primary", "primary"), ("SCH-02", "Merrow Fen Primary", "primary"), ("SCH-03", "Larkspur Hill Primary", "primary"),
           ("SCH-04", "Thornby Cross Primary", "primary"), ("SCH-05", "Stellan Park Secondary", "secondary"), ("SCH-06", "Oakhurst Vale Secondary", "secondary")]
NEEDS = ["autism", "speech and language", "social, emotional and mental health", "physical disability"]
CHARGE, EARLY_DAYS = 80.0, 14   # illustrative: half price when paid within 14 days
EHC_DAYS = 140                  # 20 weeks


def _xml(root, tag, rows):
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<{root}>\n' + "".join(
        f"  <{tag}>" + "".join(f"<{k}>{escape(str(v))}</{k}>" for k, v in r.items()) + f"</{tag}>\n" for r in rows) + f"</{root}>\n"


def _age(dob, day):
    return day.year - dob.year - ((day.month, day.day) < (dob.month, dob.day))


def next_working_day(d):
    d += timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def add_services(W, landed, seed, start, end, days, mondays, pmap, people, occupied, streets, leavers, accounts, tenancies, claims, referrals, packages,
                 avoid):
    """Writes the files and returns (planted, must_pass, patterns, metrics, supporting). `avoid`: properties another planted problem uses."""
    rng = random.Random(seed + 1)
    planted, must_pass, metrics, supporting = {}, {}, {}, {}
    person = {p["resident_id"]: p for p in people}
    flagged = {p["uprn"] for p in leavers} | set(avoid)
    claimants = {c["res"] for c in claims}
    tenants = {t["resident"] for t in tenancies}
    quiet = [u for u in sorted(occupied) if u not in flagged and not claimants & {p["resident_id"] for p in occupied[u]}]
    owners = [u for u in quiet if not tenants & {p["resident_id"] for p in occupied[u]}]
    snapshot = datetime(start.year, start.month, start.day, 6)

    # ------------------------------------------------------------ education: schools, pupils, admissions
    sites = [p["uprn"] for p in pmap.values() if not p["residential"]]
    W.csv(landed("education", "school_admissions", "school", start, f"school_{S('2026-10-01')}.csv"),
          ["school_code", "school_name", "phase", "uprn", "ward_code", "places_per_year"],
          [[c, n, ph, sites[i % len(sites)], pmap[sites[i % len(sites)]]["ward"], 60 if ph == "primary" else 180] for i, (c, n, ph) in enumerate(SCHOOLS)])
    families = [u for u in sorted(occupied) if len(occupied[u]) >= 2 and any(25 <= _age(p["dob"], start) <= 55 for p in occupied[u])]
    pupils, homes_with_children = [], []
    for u in families:
        if rng.random() < 0.45:
            homes_with_children.append(u)
            for _ in range(rng.choice([1, 1, 2])):
                yg = rng.randint(0, 11)
                pupils.append(dict(pupil_ref=f"PU-{len(pupils) + 1:06d}", school_code=rng.choice([s[0] for s in SCHOOLS if s[2] == ("primary" if yg <= 6 else "secondary")]),
                                   uprn=u, year_group=yg, sen_support=rng.choices(["none", "sen_support"], [85, 15])[0],
                                   free_school_meals=str(rng.random() < 0.25).lower(), enrolled_on=f"{2026 - (yg if yg <= 6 else yg - 7)}-09-01", left_on="",
                                   updated_at=snapshot.isoformat()))
    plans = []
    for p in rng.sample(pupils, max(12, len(pupils) // 4)):
        requested = D(2026, rng.randint(4, 7), rng.randint(1, 28))
        took = rng.randint(100, EHC_DAYS) if rng.random() < 0.6 else rng.randint(EHC_DAYS + 1, 190)
        issued = requested + timedelta(days=took)
        issued = issued if start <= issued <= end else None
        if issued:
            p["sen_support"] = "ehc_plan"
        plans.append([f"EHC-{len(plans) + 1:05d}", p["pupil_ref"], rng.choice(NEEDS), requested, issued])
    W.text(landed("education", "pupil_records", "pupil", start, f"school_census_{S('2026-10')}.xml"), _xml("SchoolCensus", "Pupil", pupils))
    plan_header = ["plan_ref", "pupil_ref", "primary_need", "requested_on", "issued_on", "status", "updated_at"]
    W.csv(landed("education", "pupil_records", "ehc_plan", start, f"ehc_plan_{S('2026-10-01')}.csv"), plan_header,
          [[r, pu, need, req.isoformat(), "", "in_assessment", snapshot.isoformat()] for r, pu, need, req, _ in plans])
    by = defaultdict(list)
    for r, pu, need, req, iss in plans:
        if iss:
            by[iss].append([r, pu, need, req.isoformat(), iss.isoformat(), "issued", f"{iss}T16:00:00"])
    for d, rows in sorted(by.items()):
        W.csv(landed("education", "pupil_records", "ehc_plan", d, f"ehc_plan_{d}.csv"), plan_header, rows)
    half_term = monday_on_or_after(D(2026, 10, 26))
    attendance, wrong = [], None
    for wk in mondays:
        if wk == half_term:
            continue
        rows = []
        for p in pupils:
            possible = 2 if wk == mondays[-1] else 10     # the last week ends with the data, on the Monday
            attended = possible if rng.random() < 0.7 else max(0, possible - rng.randint(1, min(4, possible)))
            rows.append([f"ATT-{p['pupil_ref'][3:]}-{wk:%Y%m%d}", p["pupil_ref"], p["school_code"], wk.isoformat(), possible, attended])
        if wk == monday_on_or_after(D(2026, 11, 9)):
            wrong = rows[3]
            wrong[5] = 12                                 # planted 10: more sessions than the school was open
        attendance += rows
        W.csv(landed("education", "pupil_records", "attendance", min(end, wk + timedelta(days=4)), f"attendance_{wk}.csv", hour=17),
              ["attendance_id", "pupil_ref", "school_code", "week_start", "sessions_possible", "sessions_attended"], rows)
    planted["10_attendance_more_than_possible"] = dict(
        what="A weekly return that says a pupil attended 12 of 10 sessions.", keys={"attendance_id": wrong[0]},
        rule="silver_pupil_records_attendance: attended_not_more_than_possible", action="quarantine", count=1)
    good = [r for r in attendance if r is not wrong]
    metrics["School attendance rate"] = round(sum(r[5] for r in good) / sum(r[4] for r in good), 6)
    issued = [p for p in plans if p[4]]
    in_time = [p for p in issued if (p[4] - p[3]).days <= EHC_DAYS]
    metrics["EHC plans issued within 20 weeks rate"] = round(len(in_time) / len(issued), 6)
    supporting.update(pupils=len(pupils), ehc_plans_issued=len(issued), ehc_plans_issued_within_20_weeks=len(in_time))

    # planted people: each lives in a home nothing else is planted on
    singles = [u for u in owners if len(occupied[u]) == 1 and 30 <= _age(occupied[u][0]["dob"], start) <= 60]
    far, faker_home, dup_home, twin_home = singles[0], singles[1], singles[2], singles[3]
    apps = []
    for u in rng.sample([h for h in homes_with_children if h not in flagged], min(len(homes_with_children) // 4, 2000)):
        parent = next(p for p in occupied[u] if 25 <= _age(p["dob"], start) <= 55)
        apps.append(dict(who=parent, uprn=u, school=rng.choice(SCHOOLS[:4])[0], on=rng.choice(days), status="submitted"))
    liar = occupied[far][0]                               # planted 11: lives at `far`, applies from `faker_home`, beside the school
    apps.append(dict(who=liar, uprn=faker_home, school=SCHOOLS[0][0], on=D(2026, 10, 13), status="submitted"))
    for i, a in enumerate(apps):
        a["id"] = f"ADM-{i + 1:06d}"
    by = defaultdict(list)
    for a in apps:
        by[a["on"]].append([a["id"], f"AC-{a['id'][4:]}", a["who"]["first"], a["who"]["last"], a["who"]["dob"].isoformat(), a["uprn"], a["school"], 2027, a["on"].isoformat(),
                            a["status"], f"{a['on']}T15:00:00"])
    for d, rows in sorted(by.items()):
        W.csv(landed("education", "school_admissions", "application", d, f"application_{d}.csv", hour=18),
              ["application_id", "child_ref", "first_name", "last_name", "date_of_birth", "uprn", "school_code", "entry_year", "applied_on", "status", "updated_at"], rows)
    planted["11_school_application_from_another_address"] = dict(
        what="A school application from an address where the applicant is neither registered to vote nor liable for council tax.",
        keys={"check_type": "school_application", "record_key": apps[-1]["id"]}, rule="gold_fraud_check: reason = 'not_registered_at_address'", action="flag", count=1)

    # ------------------------------------------------------------ parking
    permits = []

    def permit(who, uprn, kind="resident", status="active", since=None):
        n = len(permits) + 1
        since = since or D(2026, rng.randint(1, 9), rng.randint(1, 28))
        permits.append(dict(id=f"PP-{n:06d}", kind=kind, who=who, uprn=uprn, reg=f"LC{n % 100:02d} Z{n:05d}", zone=pmap[uprn]["ward"], since=since,
                            to=since + timedelta(days=364), status=status))
        return permits[-1]

    for u in rng.sample([x for x in sorted(occupied) if x not in flagged], len(occupied) // 4):
        permit(occupied[u][0], u, kind="business" if rng.random() < 0.05 else "resident")
    gone = leavers[0]                                     # planted 12: left the address, permit still in force
    stale = permit(dict(first=gone["first"], last=gone["last"], dob=gone["dob"]), gone["uprn"], since=D(2026, 2, 2))
    held = permits[0]                                     # planted 13: fined for having no permit, holds one
    W.csv(landed("parking", "parking_permits", "permit", start, f"permit_{S('2026-10-01')}.csv"),
          ["permit_id", "permit_type", "first_name", "last_name", "date_of_birth", "uprn", "vehicle_reg", "zone_code", "valid_from", "valid_to", "status", "updated_at"],
          [[p["id"], p["kind"], p["who"]["first"], p["who"]["last"], p["who"]["dob"].isoformat(), p["uprn"], p["reg"], p["zone"], p["since"].isoformat(), p["to"].isoformat(),
            p["status"], snapshot.isoformat()] for p in permits])
    planted["12_parking_permit_after_moving_out"] = dict(
        what="A resident parking permit still in force for someone who has left the address and the electoral register.",
        keys={"check_type": "parking_permit", "record_key": stale["id"]}, rule="gold_fraud_check: reason = 'not_registered_at_address'", action="flag", count=1)
    ward_streets = defaultdict(list)
    for s in streets:
        ward_streets[s[2]].append(s[0])
    notices, pays = [], []
    for i in range(max(200, len(occupied) // 3)):
        zone = rng.choice(sorted(ward_streets))
        issued_at = datetime.combine(rng.choice(days), datetime.min.time()) + timedelta(hours=rng.randint(8, 18), minutes=rng.randint(0, 59))
        notices.append(dict(ref=f"PCN-{i + 1:07d}", reg=f"LX{i % 100:02d} Y{i:05d}", why=rng.choice(["no_permit", "no_ticket", "loading_bay", "double_yellow"]),
                            street=rng.choice(ward_streets[zone]), zone=zone, at=issued_at, status="issued", closed=None))
    caught = notices[4]
    caught.update(reg=held["reg"], why="no_permit", zone=held["zone"], street=ward_streets[held["zone"]][0], status="challenged",
                  closed=caught["at"] + timedelta(days=1))
    for n in notices:
        if n is caught:
            continue
        roll = rng.random()
        if roll < 0.05:
            n.update(status="cancelled", closed=n["at"] + timedelta(days=3))
        elif roll < 0.75:
            paid_on = n["at"].date() + timedelta(days=rng.randint(1, 28))
            if paid_on <= end:
                pays.append([f"PCP-{len(pays) + 1:06d}", n["ref"], paid_on, CHARGE / 2 if (paid_on - n["at"].date()).days <= EARLY_DAYS else CHARGE, rng.choice(["card", "phone"])])
                n.update(status="paid", closed=datetime.combine(paid_on, datetime.min.time()) + timedelta(hours=20))
    events = defaultdict(list)
    for n in notices:
        row = dict(pcn_ref=n["ref"], vehicle_reg=n["reg"], contravention=n["why"], street_code=n["street"], zone_code=n["zone"], issued_at=n["at"].isoformat(),
                   charge_amount=CHARGE)
        events[n["at"].date()].append(dict(row, status="issued", updated_at=n["at"].isoformat()))
        if n["closed"] and n["closed"].date() <= end:
            events[n["closed"].date()].append(dict(row, status=n["status"], updated_at=n["closed"].isoformat()))
        else:
            n["status"] = "issued"
    for d, rows in sorted(events.items()):
        W.jsonl(landed("parking", "penalty_charges", "penalty_charge", d, f"pcn_{d}.jsonl", hour=21), rows)
    by = defaultdict(list)
    for r in pays:
        by[r[2]].append([r[0], r[1], r[2].isoformat(), f"{r[3]:.2f}", r[4]])
    for d, rows in sorted(by.items()):
        W.csv(landed("parking", "penalty_charges", "pcn_payment", d, f"pcn_payment_{d}.csv", hour=21), ["payment_id", "pcn_ref", "paid_on", "amount", "method"], rows)
    planted["13_penalty_charge_despite_permit"] = dict(
        what="A penalty charge for having no permit, issued to a vehicle that held a valid one for that zone.", keys={"pcn_ref": caught["ref"]},
        rule="gold_fact_penalty_charge: issued_despite_permit = true", action="flag", count=1)
    live = [n for n in notices if n["status"] != "cancelled"]
    metrics["Penalty charge payment rate"] = round(len(pays) / len(live), 6)
    supporting.update(penalty_charges_issued=len(live), penalty_charges_paid=len(pays), active_parking_permits=len(permits))

    # ------------------------------------------------------------ care: children's social care
    kids = [p for p in pupils]
    refs = []
    for i in range(max(80, len(kids) // 5)):
        on = rng.choice(days[:-5])
        due = next_working_day(on)
        decided = due if rng.random() < 0.85 else due + timedelta(days=rng.randint(1, 4))
        refs.append([f"CSR-{i + 1:05d}", f"CH-{i + 1:05d}", rng.choice(kids)["uprn"], on, rng.choice(["school", "police", "health", "family", "other"]),
                     rng.choice(["worry about neglect", "family under strain", "injury noticed at school", "missing from home"]), decided,
                     rng.choice(["assessment", "early_help", "no_further_action"])])
    ref_header = ["referral_id", "child_id", "uprn", "referred_on", "source", "reason", "decided_on", "outcome", "updated_at"]
    events = defaultdict(list)
    for r in refs:
        events[r[3]].append(r[:3] + [r[3].isoformat(), r[4], r[5], "", "pending", f"{r[3]}T12:00:00"])
        events[r[6]].append(r[:3] + [r[3].isoformat(), r[4], r[5], r[6].isoformat(), r[7], f"{r[6]}T17:00:00"])
    for d, rows in sorted(events.items()):
        W.csv(landed("care", "childrens_social_care", "child_referral", d, f"child_referral_{d}.csv", hour=20), ref_header, rows)
    quick = [r for r in refs if r[6] <= next_working_day(r[3])]
    metrics["Children's referrals decided within one working day rate"] = round(len(quick) / len(refs), 6)
    supporting.update(childrens_referrals_decided=len(refs), childrens_referrals_decided_within_one_working_day=len(quick))
    cplans = []
    for i, r in enumerate([r for r in refs if r[7] == "assessment"][: max(16, len(refs) // 4)]):
        due = rng.choice(days)
        ahead = i % 4 == 3
        cplans.append([f"CPL-{i + 1:04d}", r[1], ["child_in_need", "child_protection", "child_in_care"][i % 3], due - timedelta(days=90),
                       due + timedelta(days=90) if ahead else due, None if ahead else max(start, due - timedelta(days=rng.randint(0, 6)))])
    late = next(p for p in cplans if p[2] == "child_protection" and p[5])
    late[4], late[5] = D(2026, 11, 12), None           # planted 14: a child protection review nobody held
    W.csv(landed("care", "childrens_social_care", "child_plan", end, f"child_plan_{end}.csv"),
          ["plan_ref", "child_id", "plan_type", "started_on", "review_due_on", "reviewed_on", "case_note", "updated_at"],
          [[p[0], p[1], p[2], p[3].isoformat(), p[4].isoformat(), p[5].isoformat() if p[5] else "", "Visited; plan unchanged.", f"{end}T06:00:00"] for p in cplans])
    planted["14_child_protection_review_overdue"] = dict(
        what="A child protection plan 18 days past its review date with no review held.", keys={"plan_ref": late[0]},
        rule="gold_child_plan_review_check: review_status = 'overdue'", action="flag", count=1)

    # ------------------------------------------------------------ residents: changes person matching has to handle
    def crm(rid, p, uprn, last=None, first=None, when=f"{S('2026-11-10T10:00:00')}", created=f"{S('2026-11-10T10:00:00')}"):
        n = int(rid[4:])
        return [rid, first or p["first"], last or p["last"], p["dob"].isoformat(), uprn, f"{pmap[uprn]['line1']}, {pmap[uprn]['postcode']}", f"07700 900{n % 1000:03d}",
                f"resident{n}@example.test", created, when]

    twice, twin_of = occupied[dup_home][0], occupied[twin_home][0]
    typo = twice["last"][:-1]                             # planted 15: the same person again, last letter of the surname missing
    other_first = next(f for f in ("Alex", "Bea", "Cal") if f[0] != twin_of["first"][0])
    movers = [t for t in tenancies if t["start"] < start and t["uprn"] not in flagged and t["resident"] not in claimants
              and len(occupied[t["uprn"]]) == 1]
    mover = movers[0]                                     # planted 16: a council tenant who tells us they live somewhere else
    new_home = singles[4]
    W.csv(landed("residents", "contact_crm", "resident", D(2026, 11, 10), f"resident_{S('2026-11-10')}.csv"),
          ["resident_id", "first_name", "last_name", "date_of_birth", "uprn", "address_text", "phone", "email", "created_at", "updated_at"],
          [crm("RES-800001", twice, dup_home, last=typo), crm("RES-800002", twin_of, twin_home, first=other_first),
           crm(mover["resident"], person[mover["resident"]], new_home, created=f"{S('2024-01-01T09:00:00')}")])
    planted["15_same_person_twice_with_a_misspelt_name"] = dict(
        what="One person with two contact centre records, the second with a letter missing from the surname: merged into one golden record.",
        keys={"master_person_id": twice["resident_id"], "duplicate_resident_id": "RES-800001"}, rule="gold_golden_record: contact_records = 2", action="flag", count=1)
    planted["16_council_tenant_living_elsewhere"] = dict(
        what="A council tenant whose own contact record gives another home address while the tenancy is active.",
        keys={"check_type": "council_tenancy", "record_key": mover["ref"]}, rule="gold_fraud_check: reason = 'gives_another_home_address'", action="flag", count=1)
    must_pass["twins_are_not_merged"] = dict(
        what="Twins: same surname, date of birth and address, different first names. Sent to a person to decide, never merged.",
        keys={"resident_id": twin_of["resident_id"], "twin_resident_id": "RES-800002"}, expect="gold_person_match: match_status = 'review'")
    metrics["Duplicate resident records merged"] = 1

    # ------------------------------------------------------------ emergency response
    home_now = {p["resident_id"]: p["uprn"] for p in people}
    home_now[mover["resident"]] = new_home
    live_care = {p["person"] for p in packages if not p["end"]}
    care_homes = {home_now[r[2]] for r in referrals if r[1] in live_care and r[2]}
    lives = defaultdict(list)
    for p in people:
        lives[home_now[p["resident_id"]]].append(p["dob"])
    lives[dup_home].append(twice["dob"])
    lives[twin_home].append(twin_of["dob"])

    def first_to_check(u, day):
        return u in care_homes or any(_age(b, day) >= 75 for b in lives[u])

    on_street = defaultdict(list)
    for u in sorted(occupied):
        on_street[pmap[u]["street"]].append(u)
    missed = next(u for u in sorted(care_homes) if u in occupied)   # planted 17: arranged care, inside the flood, nobody called
    flood_street = pmap[missed]["street"]
    others = rng.sample([s for s in sorted(on_street) if s != flood_street], 3)
    incidents, affected, checks = [], [], []
    for i, (kind, st, day) in enumerate([("flood", flood_street, D(2026, 11, 17)), ("power_cut", others[0], D(2026, 10, 8)),
                                         ("gas_leak", others[1], D(2026, 10, 29)), ("fire", others[2], D(2026, 11, 22))]):
        iid, declared = f"INC-{i + 1:04d}", datetime(day.year, day.month, day.day, 5 + i, 30)
        down = declared + timedelta(hours=rng.randint(6, 40))
        incidents.append(dict(incident_id=iid, incident_type=kind, ward_code=pmap[on_street[st][0]]["ward"], declared_at=declared.isoformat(), stood_down_at=down.isoformat(),
                              severity="major" if kind == "flood" else "minor", status="closed", updated_at=down.isoformat()))
        for u in on_street[st]:
            affected.append([f"AFF-{len(affected) + 1:05d}", iid, u, str(kind == "flood" and rng.random() < 0.4).lower(), (declared + timedelta(minutes=45)).isoformat()])
            if u == missed:
                checks.append([iid, u, declared + timedelta(hours=3), "no_answer"])
            elif first_to_check(u, day) or rng.random() < 0.5:
                checks.append([iid, u, declared + timedelta(hours=rng.randint(1, 5)), rng.choices(["safe", "needs_help"], [90, 10])[0]])
    for r in incidents:
        W.jsonl(landed("emergency", "emergency_response", "incident", date.fromisoformat(r["updated_at"][:10]), f"incident_{r['incident_id']}.jsonl", hour=23), [r])
    W.csv(landed("emergency", "emergency_response", "affected_property", end, f"affected_property_{end}.csv"),
          ["affected_id", "incident_id", "uprn", "evacuated", "recorded_at"], affected)
    W.csv(landed("emergency", "emergency_response", "welfare_check", end, f"welfare_check_{end}.csv"),
          ["check_id", "incident_id", "uprn", "checked_at", "outcome"],
          [[f"WCH-{i + 1:05d}", iid, u, ts.isoformat(), o] for i, (iid, u, ts, o) in enumerate(checks)])
    planted["17_priority_home_not_reached_in_flood"] = dict(
        what="A home with arranged care inside the flood cordon where the only welfare check got no answer.", keys={"incident_id": "INC-0001", "uprn": missed},
        rule="gold_emergency_priority_home: follow_up = 'visit_now'", action="flag", count=1)
    metrics["Priority homes not reached in an emergency"] = 1
    metrics["Claims for fraud review"] = 4                # planted 3, 11, 12 and 16
    supporting.update(homes_affected_by_emergencies=len(affected), school_applications=len(apps))

    patterns = {
        "golden_record": "gold_person_match scores each pair out of 100; gold_golden_record merges 90 and over, and leaves 75 to 89 for a person to decide",
        "fraud_prevention": "gold_fraud_check: permits, school applications, tenancies, council tax support and discounts against who lives at the address",
        "statutory_reporting": "gold_statutory_return: attendance, EHC plans, children's referrals and council tax, with small numbers withheld",
        "statutory_deadlines": "EHC plans in 20 weeks; children's referrals decided in one working day; child protection reviews by their due date",
        "least_data_shared": "emergency response sees that a property receives care, never who, why or from whom",
    }
    return planted, must_pass, patterns, metrics, supporting
