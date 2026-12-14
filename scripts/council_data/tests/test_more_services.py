"""Education, parking, children's social care, emergency response, person matching and fraud checks: each planted problem is in
the files exactly once, the twins must not be merged, and the expected figures follow from the files. Each check recomputes
from the landed files what the Gold SQL computes."""
import os
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date, timedelta

import pytest
import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
sys.path.insert(0, os.path.dirname(__file__))
from test_contracts import CONTRACTS  # noqa: E402
from test_generators import data, files, jsonl, latest, rows  # noqa: E402,F401 - `data` is the shared fixture


def _distance_one(a, b):
    """One letter added, removed or changed: what LEVENSHTEIN(a, b) = 1 accepts."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[i + 1:] == b[i + 1:] or a[i:] == b[i + 1:] or a[i + 1:] == b[i:]


def _sources(out):
    crm = latest(rows(out, "residents", "contact_crm", "resident"), "resident_id", "updated_at")
    electors = [e for e in latest(rows(out, "residents", "electoral_register", "elector"), "elector_id", "left_on").values() if not e["left_on"]]
    accts = latest(rows(out, "revenues", "council_tax", "ct_account"), "account_ref", "updated_at")
    liable = [dict(p, uprn=accts[p["account_ref"]]["uprn"]) for p in rows(out, "revenues", "council_tax", "ct_liable_person")
              if accts[p["account_ref"]]["status"] == "open"]
    permits = [p for p in latest(rows(out, "parking", "parking_permits", "permit"), "permit_id", "updated_at").values() if p["status"] == "active"]
    apps = [a for a in latest(rows(out, "education", "school_admissions", "application"), "application_id", "updated_at").values() if a["status"] != "withdrawn"]
    return crm, electors, accts, liable, permits, apps


def _score(a, b):
    if a["date_of_birth"] == b["date_of_birth"]:
        s = 40
    elif a["date_of_birth"] == f"{b['date_of_birth'][:4]}-{b['date_of_birth'][8:]}-{b['date_of_birth'][5:7]}":
        s = 25
    else:
        return 0
    la, lb, fa, fb = a["last_name"].lower(), b["last_name"].lower(), a["first_name"].lower(), b["first_name"].lower()
    if la != lb and not _distance_one(la, lb):
        return 0
    return s + (25 if la == lb else 15) + (20 if fa == fb else 3 if fa[0] == fb[0] else 0) + (15 if a["uprn"] == b["uprn"] else 0)


def _contact_pairs(out):
    crm = _sources(out)[0]
    seen = defaultdict(list)
    for r in crm.values():
        seen[r["date_of_birth"]].append(r)
        seen[r["uprn"]].append(r)
    return {(a["resident_id"], b["resident_id"]): _score(a, b) for grp in seen.values() for a in grp for b in grp if a["resident_id"] < b["resident_id"]}


def test_15_the_misspelt_second_record_is_the_only_one_merged_and_twins_are_left_to_a_person(data):  # noqa: F811
    out, m = data
    pairs = _contact_pairs(out)
    k = m["planted"]["15_same_person_twice_with_a_misspelt_name"]["keys"]
    assert {p for p, s in pairs.items() if s >= 90} == {(k["master_person_id"], k["duplicate_resident_id"])}
    t = m["must_pass"]["twins_are_not_merged"]["keys"]
    assert 75 <= pairs[(t["resident_id"], t["twin_resident_id"])] < 90


def test_a_match_on_name_and_birth_date_alone_is_never_automatic():
    a = dict(first_name="Alex", last_name="Merrow", date_of_birth="1980-03-04", uprn="1")
    assert _score(a, a) == 100
    assert _score(a, dict(a, uprn="2")) == 85                              # moved, or a different person with the same name
    assert _score(a, dict(a, first_name="Anna")) == 83                     # twins who share an initial
    assert _score(a, dict(a, last_name="Merow")) == 90                     # one letter missing, same address
    assert _score(a, dict(a, date_of_birth="1980-04-03")) == 85            # day and month swapped
    assert _score(a, dict(a, date_of_birth="1950-03-04")) == 0             # parent and child with the same name


def test_11_12_and_16_are_the_only_claims_for_review(data):  # noqa: F811
    out, m = data
    crm, electors, accts, liable, permits, apps = _sources(out)
    lives = defaultdict(list)
    for p in electors + liable:
        lives[p["uprn"]].append((p["last_name"].lower(), p["date_of_birth"]))

    def there(c):
        ln = c["last_name"].lower()
        return any(d == c["date_of_birth"] and (x == ln or _distance_one(x, ln)) for x, d in lives[c["uprn"]])

    review = {("parking_permit", p["permit_id"]) for p in permits if p["permit_type"] == "resident" and not there(p)}
    review |= {("school_application", a["application_id"]) for a in apps if not there(a)}
    tens = latest(rows(out, "housing", "housing_management", "tenancy"), "tenancy_ref", "updated_at")
    review |= {("council_tenancy", t["tenancy_ref"]) for t in tens.values()
               if t["status"] == "active" and t["resident_id"] in crm and crm[t["resident_id"]]["uprn"] != t["uprn"]}
    review |= {("council_tax_support", c["claim_id"]) for c in rows(out, "revenues", "benefits", "support_claim")
               if c["decision"] != "refused" and c["resident_id"] in crm and crm[c["resident_id"]]["uprn"] != accts[c["account_ref"]]["uprn"]}
    want = [m["planted"][k]["keys"] for k in ("11_school_application_from_another_address", "12_parking_permit_after_moving_out", "16_council_tenant_living_elsewhere")]
    assert review == {(k["check_type"], k["record_key"]) for k in want}
    assert m["expected"]["metrics"]["Claims for fraud review"] == len(review) + 1   # planted 3, the single person discount


def test_10_the_impossible_attendance_is_the_only_one_and_the_rate_leaves_it_out(data):  # noqa: F811
    out, m = data
    att = rows(out, "education", "pupil_records", "attendance")
    bad = [a for a in att if int(a["sessions_attended"]) > int(a["sessions_possible"])]
    assert [a["attendance_id"] for a in bad] == [m["planted"]["10_attendance_more_than_possible"]["keys"]["attendance_id"]]
    good = [a for a in att if a not in bad]
    rate = sum(int(a["sessions_attended"]) for a in good) / sum(int(a["sessions_possible"]) for a in good)
    assert round(rate, 6) == pytest.approx(m["expected"]["metrics"]["School attendance rate"])


def test_statutory_deadlines_follow_from_the_files(data):  # noqa: F811
    out, m = data
    e = m["expected"]["metrics"]
    d = date.fromisoformat
    plans = [p for p in latest(rows(out, "education", "pupil_records", "ehc_plan"), "plan_ref", "updated_at").values() if p["issued_on"]]
    assert round(sum((d(p["issued_on"]) - d(p["requested_on"])).days <= 140 for p in plans) / len(plans), 6) == pytest.approx(e["EHC plans issued within 20 weeks rate"])
    refs = [r for r in latest(rows(out, "care", "childrens_social_care", "child_referral"), "referral_id", "updated_at").values() if r["decided_on"]]

    def limit(on):   # the next working day
        on += timedelta(days=1)
        while on.weekday() >= 5:
            on += timedelta(days=1)
        return on

    assert round(sum(d(r["decided_on"]) <= limit(d(r["referred_on"])) for r in refs) / len(refs), 6) == \
        pytest.approx(e["Children's referrals decided within one working day rate"])
    late = [p["plan_ref"] for p in rows(out, "care", "childrens_social_care", "child_plan") if not p["reviewed_on"] and p["review_due_on"] < p["updated_at"][:10]]
    assert late == [m["planted"]["14_child_protection_review_overdue"]["keys"]["plan_ref"]]


def test_13_the_penalty_charge_despite_a_permit_is_the_only_one(data):  # noqa: F811
    out, m = data
    pcns = {}
    for r in sorted(jsonl(out, "parking", "penalty_charges", "penalty_charge"), key=lambda r: r["updated_at"]):
        pcns[r["pcn_ref"]] = r
    held = {(p["vehicle_reg"], p["zone_code"]): p for p in rows(out, "parking", "parking_permits", "permit")}
    wrong = [k for k, r in pcns.items() if r["contravention"] == "no_permit" and (p := held.get((r["vehicle_reg"], r["zone_code"])))
             and p["valid_from"] <= r["issued_at"][:10] <= p["valid_to"]]
    assert wrong == [m["planted"]["13_penalty_charge_despite_permit"]["keys"]["pcn_ref"]]
    live = {k for k, r in pcns.items() if r["status"] != "cancelled"}
    paid = {p["pcn_ref"] for p in rows(out, "parking", "penalty_charges", "pcn_payment")} & live
    assert round(len(paid) / len(live), 6) == pytest.approx(m["expected"]["metrics"]["Penalty charge payment rate"])


def test_17_the_home_nobody_reached_is_the_only_one(data):  # noqa: F811
    out, m = data
    crm = _sources(out)[0]
    incidents = {i["incident_id"]: i["declared_at"][:10] for i in jsonl(out, "emergency", "emergency_response", "incident")}
    packs = latest(rows(out, "care", "adult_social_care", "care_package"), "package_ref", "updated_at")
    res_of = {r["person_id"]: r["resident_id"] for r in rows(out, "care", "adult_social_care", "care_referral")}
    care = {crm[res_of[p["person_id"]]]["uprn"] for p in packs.values() if not p["end_date"] and res_of.get(p["person_id"])}
    births = defaultdict(list)
    for r in crm.values():
        births[r["uprn"]].append(r["date_of_birth"])
    reached = {(c["incident_id"], c["uprn"]) for c in rows(out, "emergency", "emergency_response", "welfare_check") if c["outcome"] in ("safe", "needs_help")}
    missed = []
    for a in rows(out, "emergency", "emergency_response", "affected_property"):
        day = incidents[a["incident_id"]]
        older = any(f"{int(b[:4]) + 75}{b[4:]}" <= day for b in births[a["uprn"]])
        if (older or a["uprn"] in care) and (a["incident_id"], a["uprn"]) not in reached:
            missed.append((a["incident_id"], a["uprn"]))
    k = m["planted"]["17_priority_home_not_reached_in_flood"]["keys"]
    assert missed == [(k["incident_id"], k["uprn"])]


def test_children_are_never_named(data):  # noqa: F811
    out, _ = data
    for f in files(out, "education", "pupil_records", "pupil"):
        for p in ET.parse(f).getroot().iter("Pupil"):
            assert {c.tag for c in p}.isdisjoint({"first_name", "last_name", "name", "date_of_birth"})
    for p in CONTRACTS.rglob("*.yaml"):
        if p.name.startswith("_"):
            continue
        names = {f["name"] for f in yaml.safe_load(p.read_text(encoding="utf-8"))["model"]["fields"]}
        if names & {"pupil_ref", "child_id"}:
            assert names.isdisjoint({"first_name", "last_name", "date_of_birth"}), p.name


def test_what_other_services_learn_about_care_is_one_flag():
    gold = yaml.safe_load((CONTRACTS / "care/adult_social_care/contracts/gold/gold_care_flag.yaml").read_text(encoding="utf-8"))
    assert [f["name"] for f in gold["model"]["fields"]] == ["uprn", "receives_care"]
    for p in CONTRACTS.rglob("gold_*.yaml"):
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        if doc["info"]["domain"] == "care":
            continue
        reads = [x["path"] for x in doc.get("links") or []] + [str((doc.get("source") or {}).get("path", ""))]
        assert all("{silver_layer}" not in r and "{bronze_layer}" not in r for r in reads if "_care`" in r), p.name
