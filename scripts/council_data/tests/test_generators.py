"""Every planted problem must really be in the generated files, exactly once; the must-pass cases must be there and valid;
the expected figures in the manifest must follow from the files; and the same seed must give the same bytes. Each check
recomputes from the landed files what the Gold SQL computes."""
import csv
import glob
import json
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from generators.generate import generate, tree_hash  # noqa: E402

SEED = 20261207
CARE_RE = re.compile(r"care package|care assessment|carer visits|personal care|social worker", re.I)


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    out = str(tmp_path_factory.mktemp("council"))
    m = generate(os.environ.get("COUNCIL_SCALE", "demo"), out, SEED)
    return out, m


def files(out, domain, system, table, pattern="*"):
    return sorted(glob.glob(os.path.join(out, "landing", domain, system, table, "y_*", "m_*", "d_*", "h_*", pattern)))


def rows(out, domain, system, table):
    got = []
    for f in files(out, domain, system, table, "*.csv"):
        with open(f, encoding="utf-8", newline="") as fh:
            got += list(csv.DictReader(fh))
    return got


def latest(rs, key, sort):
    out = {}
    for r in sorted(rs, key=lambda r: r[sort]):
        out[r[key]] = r
    return out


def jsonl(out, domain, system, table):
    return [json.loads(line) for f in files(out, domain, system, table) for line in open(f, encoding="utf-8") if line.strip()]


def test_same_seed_same_bytes(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    generate("demo", str(a), SEED)
    generate("demo", str(b), SEED)
    assert tree_hash(str(a)) == tree_hash(str(b))


def test_every_planted_problem_listed_with_rule_action_and_count(data):
    _, m = data
    assert len(m["planted"]) == 23
    for k, p in m["planted"].items():
        # housing assurance problems are backlogs (many records, shrinking over time); every other one is a single record
        assert p["rule"] and p["action"] in ("flag", "quarantine") and (p["count"] >= 1 if k.startswith("h") else p["count"] == 1), k


def _billing(out):
    props = latest(rows(out, "places", "address_register", "property"), "uprn", "uprn")
    electors = latest(rows(out, "residents", "electoral_register", "elector"), "elector_id", "left_on")
    tens = latest(rows(out, "housing", "housing_management", "tenancy"), "tenancy_ref", "updated_at")
    accts = latest(rows(out, "revenues", "council_tax", "ct_account"), "account_ref", "updated_at")
    occ = {e["uprn"] for e in electors.values() if not e["left_on"]} | {t["uprn"] for t in tens.values() if t["status"] == "active"}
    n = defaultdict(int)
    for a in accts.values():
        if a["status"] == "open":
            n[a["uprn"]] += 1
    bills = defaultdict(set)
    for bill in rows(out, "revenues", "council_tax", "ct_bill"):
        account = accts[bill["account_ref"]]
        if bill["period_month"] == "2026-11-01" and account["status"] == "open":
            bills[account["uprn"]].add(bill["bill_id"])
    status = {}
    for u, p in props.items():
        if p["is_residential"] != "true":
            continue
        status[u] = ("missing_account" if u in occ and not n[u] else "multiple_accounts" if n[u] > 1 else
                     "missing_instalment" if n[u] and not bills[u] else
                     "multiple_instalments" if len(bills[u]) > 1 else
                     "occupancy_unconfirmed" if u not in occ and n[u] == 1 else "no_evidence" if u not in occ else "one_instalment")
    return status, electors, accts


def test_1_and_2_billing_check_finds_exactly_the_planted_properties(data):
    out, m = data
    status, _, _ = _billing(out)
    bad = {u: s for u, s in status.items() if s in ("missing_account", "multiple_accounts", "occupancy_unconfirmed")}
    assert bad == {m["planted"]["1_occupied_property_not_billed"]["keys"]["uprn"]: "missing_account",
                   m["planted"]["2_two_accounts_on_one_property"]["keys"]["uprn"]: "multiple_accounts"}


def test_3_single_person_discount_check_and_the_student_must_pass(data):
    out, m = data
    _, electors, accts = _billing(out)
    dis = {d["elector_id"] for d in rows(out, "revenues", "council_tax", "ct_disregard")}
    by_uprn = defaultdict(list)
    for e in electors.values():
        if not e["left_on"]:
            by_uprn[e["uprn"]].append(e["elector_id"])
    invalid, valid = set(), set()
    for d in rows(out, "revenues", "council_tax", "ct_discount"):
        if d["discount_type"] != "single_person" or d["valid_to"]:
            continue
        a = accts[d["account_ref"]]
        counted = len([e for e in by_uprn[a["uprn"]] if e not in dis])
        (valid if counted <= 1 else invalid).add(d["account_ref"])
    assert invalid == {m["planted"]["3_single_person_discount_with_two_adults"]["keys"]["account_ref"]}
    mp = m["must_pass"]["student_disregard_keeps_discount"]["keys"]
    assert mp["account_ref"] in valid and len(by_uprn[accts[mp["account_ref"]]["uprn"]]) == 2


def _jobs(out):
    jobs = latest(rows(out, "housing", "repairs", "repair_job"), "job_ref", "updated_at")
    done = {r["job_ref"] for r in rows(out, "housing", "contractor_updates", "ashby_update") if r["update_type"] == "completed"}
    done |= {r["workOrder"] for f in files(out, "housing", "contractor_updates", "brightfix_update")
             for r in json.load(open(f, encoding="utf-8")) if r["eventType"] == "JOB_COMPLETE"}
    for j in jobs.values():
        if j["status"] == "complete":
            hrs = (datetime.fromisoformat(j["completed_at"]) - datetime.fromisoformat(j["reported_at"])).total_seconds() / 3600
            j["effective"] = hrs - float(j["paused_hours"] or 0)
            j["on_time"] = j["effective"] <= int(j["target_hours"]) + 1e-9
    return jobs, done


def test_4_the_late_emergency_is_the_only_one_and_the_paused_one_passes(data):
    out, m = data
    jobs, _ = _jobs(out)
    late = {k for k, j in jobs.items() if j["priority"] == "emergency" and j["status"] == "complete" and not j["on_time"]}
    assert late == {m["planted"]["4_emergency_repair_late"]["keys"]["job_ref"]}
    mp = jobs[m["must_pass"]["paused_repair_on_time"]["keys"]["job_ref"]]
    assert mp["on_time"] and float(mp["paused_hours"]) == 20 and mp["pause_reason"] == "tenant_appointment"


def test_5_complete_without_contractor_completion_is_the_only_one(data):
    out, m = data
    jobs, done = _jobs(out)
    missing = {k for k, j in jobs.items() if j["status"] == "complete" and j["contractor_code"] != "INT" and k not in done}
    assert missing == {m["planted"]["5_complete_without_contractor_completion"]["keys"]["job_ref"]}


def _care(out):
    pk = latest(rows(out, "care", "adult_social_care", "care_package"), "package_ref", "updated_at")
    lines = [dict(line=r["visit_id"], pkg=r["package_ref"], day=r["visit_date"], d=float(r["hours_delivered"]), i=float(r["hours_invoiced"]))
             for r in rows(out, "care", "care_providers", "carewell_visit")]
    lines += [dict(line=r["ShiftRef"], pkg=r["PackageID"], day=r["ShiftDate"], d=int(r["MinutesWorked"]) / 60, i=int(r["MinutesBilled"]) / 60)
              for r in rows(out, "care", "care_providers", "homeline_shift")]
    return pk, lines


def test_6_invoice_after_package_end_is_the_only_one(data):
    out, m = data
    pk, lines = _care(out)
    after = [x for x in lines if pk[x["pkg"]]["end_date"] and x["day"] > pk[x["pkg"]]["end_date"]]
    keys = m["planted"]["6_care_invoiced_after_package_ended"]["keys"]
    assert [(x["pkg"], x["day"]) for x in after] == [(keys["package_ref"], keys["visit_date"])]


def test_7_unmatched_address_is_the_only_one_and_the_withdrawn_duplicate_is_kept(data):
    out, m = data
    props = latest(rows(out, "places", "address_register", "property"), "uprn", "uprn")
    norm = lambda s: re.sub(r"[^A-Za-z0-9]", "", s or "").upper()  # noqa: E731
    by_text = {norm(p["address_line1"] + p["postcode"]): u for u, p in props.items()}
    subs = {}
    for r in sorted(jsonl(out, "residents", "online_forms", "form_submission"), key=lambda r: r["submitted_at"]):
        subs[r["submission_id"]] = r
    unmatched = {k for k, r in subs.items() if not (r["uprn"] in props or (r["uprn"] is None and norm(r["address_text"]) in by_text))}
    assert unmatched == {m["planted"]["7_address_matches_no_property"]["keys"]["submission_id"]}
    assert [k for k, r in subs.items() if r["event_type"] == "withdrawn"] == [m["patterns"]["source_deletion"].split(":")[0]]


def test_8_humid_home_without_a_case_is_the_only_one(data):
    out, m = data
    daily = defaultdict(list)
    for r in jsonl(out, "housing", "building_sensors", "sensor_reading"):
        daily[(r["uprn"], r["read_at"][:10])].append(r["humidity_pct"])
    humid = defaultdict(set)
    for (u, d), v in daily.items():
        if sum(v) / len(v) > 70:
            humid[u].add(date.fromisoformat(d))

    def run(ds):
        best = cur = 0
        prev = None
        for d in sorted(ds):
            cur = cur + 1 if prev and (d - prev).days == 1 else 1
            best, prev = max(best, cur), d
        return best

    jobs, _ = _jobs(out)
    cases = {j["uprn"] for j in jobs.values() if j["category"] == "damp_mould" and j["status"] in ("open", "paused")}
    texts = [open(f, "rb").read().decode("latin-1") for f in files(out, "housing", "damp_reports", "inspection")]
    inspected = {re.search(r"Property: (\d{12})", t).group(1) for t in texts}
    flagged = {u for u, ds in humid.items() if run(ds) >= 14 and u not in cases and u not in inspected}
    assert flagged == {m["planted"]["8_humid_home_without_damp_case"]["keys"]["uprn"]}
    assert len(cases) == m["expected"]["metrics"]["Homes with open damp cases"]


def test_9_care_note_outside_care_is_the_only_one(data):
    out, m = data
    leaks = [r["contact_id"] for r in rows(out, "residents", "contact_crm", "contact") if r["service"] != "care" and CARE_RE.search(r["notes"])]
    assert leaks == [m["planted"]["9_care_notes_in_housing_contact"]["keys"]["contact_id"]]


def test_bills_equal_band_charge_less_reductions(data):
    out, _ = data
    for b in rows(out, "revenues", "council_tax", "ct_bill"):
        assert abs(float(b["gross_charge"]) - float(b["discount_amount"]) - float(b["support_amount"]) - float(b["net_charge"])) < 0.01, b


def test_collection_rates_follow_from_the_files(data):
    out, m = data
    e = m["expected"]["metrics"]
    paid = defaultdict(float)
    for p in rows(out, "revenues", "payments", "ct_payment"):
        paid[(p["account_ref"], p["paid_on"][:7])] += float(p["amount"])
    bills = rows(out, "revenues", "council_tax", "ct_bill")
    billed = sum(float(b["net_charge"]) for b in bills)
    got = sum(paid.get((b["account_ref"], b["period_month"][:7]), 0) for b in bills)
    assert round(got / billed, 6) == pytest.approx(e["Council tax collection rate"], abs=1e-6)
    ch, rp = defaultdict(float), defaultdict(float)
    for c in rows(out, "housing", "housing_management", "rent_charge"):
        ch[(c["tenancy_ref"], c["week_start"][:7])] += float(c["amount"])
    for p in rows(out, "housing", "housing_management", "rent_payment"):
        rp[(p["tenancy_ref"], p["paid_on"][:7])] += float(p["amount"])
    assert round(sum(rp.get(k, 0) for k in ch) / sum(ch.values()), 6) == pytest.approx(e["Rent collection rate"], abs=1e-6)


def test_repairs_requests_complaints_bins_and_care_follow_from_the_files(data):
    out, m = data
    e = m["expected"]["metrics"]
    jobs, _ = _jobs(out)
    done = [j for j in jobs.values() if j["status"] == "complete"]
    assert round(sum(j["on_time"] for j in done) / len(done), 6) == pytest.approx(e["Repairs completed on time rate"])
    req = [r for r in latest(rows(out, "residents", "contact_crm", "request"), "request_id", "closed_at").values() if r["status"] == "closed"]
    assert round(sum(r["resolved_first_contact"] == "true" for r in req) / len(req), 6) == pytest.approx(e["First-contact resolution"])
    ans = [c for c in rows(out, "residents", "contact_crm", "complaint") if c["responded_on"]]
    assert round(sum(c["responded_on"] <= c["due_on"] for c in ans) / len(ans), 6) == pytest.approx(e["Complaints answered on time rate"])
    sched = sum(int(c["households_scheduled"]) for c in rows(out, "environment", "waste_collection", "collection"))
    missed = len(rows(out, "environment", "waste_collection", "missed_bin"))
    assert round(missed / sched * 100000, 2) == pytest.approx(e["Missed bins per 100,000 collections"])
    pk, lines = _care(out)
    pm = defaultdict(lambda: [0.0, 0.0])
    for x in lines:
        end = pk[x["pkg"]]["end_date"]
        pm[(x["pkg"], x["day"][:7])][0] += 0 if (end and x["day"] > end) else x["d"]
        pm[(x["pkg"], x["day"][:7])][1] += x["i"]
    assert round(sum(i - d for d, i in pm.values() if i > d), 2) == pytest.approx(e["Care hours invoiced but not delivered"])


def test_documents_carry_the_extraction_fields(data):
    out, _ = data
    for f in files(out, "revenues", "benefits", "support_evidence"):
        t = open(f, "rb").read().decode("latin-1")
        assert re.search(r"Claim: CTS-\d{5}", t) and re.search(r"Monthly income: GBP [0-9.]+", t), f
    for f in files(out, "housing", "damp_reports", "inspection"):
        t = open(f, "rb").read().decode("latin-1")
        assert re.search(r"Inspection: INS-\d{4}", t) and re.search(r"Property: \d{12}", t), f


def test_nothing_real_appears(data):
    out, _ = data
    for r in rows(out, "residents", "contact_crm", "resident"):
        assert r["email"].endswith("@example.test") and r["phone"].startswith("07700 900") and r["uprn"].startswith("99")
    for p in rows(out, "places", "address_register", "property"):
        assert p["postcode"].startswith("LC")
