"""Synthetic data for the LakeCouncil blueprint. ILLUSTRATIVE: LakeCouncil is a fictional English council and every value is made up.

    cd scripts/council_data && python -m generators.generate --scale demo --out ../../data --seed 20261207

Writes every source the Bronze contracts read, under
    <out>/landing/<domain>/<system>/<table>/y_YYYY/m_MM/d_DD/h_HH/<file>
plus <out>/manifest.json: each planted problem with the keys that find it, the Gold flag or Silver rule that
catches it, the expected action and count, the valid edge cases that must pass, the patterns each source
tests and the expected figures for the agreed metrics. One seed always gives the same bytes; one generator
serves all three scales.

No real person, property or organisation appears: names come from made-up lists, emails end in @example.test,
phone numbers are in the 07700 900xxx drama range, children are never named, property references are 12 digits in a made-up 99 range,
postcodes use the LC area, which does not exist, and the schools, vehicles, contractors, care providers, utilities
and suppliers are invented. Council tax and penalty charges are illustrative, not any council's.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
from collections import defaultdict
from datetime import date, datetime, timedelta
from xml.sax.saxutils import escape

from .more_services import add_services
from .housing_assurance import add_housing_assurance
from .borough import add_borough
from .pdf import write_text_pdf
from .window import D, S, set_end

START, END = D(2026, 10, 1), D(2026, 11, 30)
SCALES = {
    # about 1% of benchmark: every planted problem can be counted by hand
    "demo": dict(properties=1200, tenancies=150, repairs=600, packages=36, contacts=3000, requests=1500, complaints=60, forms=400,
                 supplier_payments=300),
    # about 10%
    "integration": dict(properties=12000, tenancies=1500, repairs=6000, packages=360, contacts=30000, requests=15000, complaints=600,
                        forms=4000, supplier_payments=3000),
    # the spec's benchmark: 120,000 properties, 15,000 tenancies, 60,000 repairs
    "benchmark": dict(properties=120000, tenancies=15000, repairs=60000, packages=3600, contacts=300000, requests=150000,
                      complaints=6000, forms=40000, supplier_payments=30000),
}
FIRST = ["Alex", "Bea", "Cal", "Dana", "Eli", "Fen", "Gus", "Hana", "Ivo", "Jo", "Kit", "Lio", "Mae", "Nia", "Oli", "Pip",
         "Quin", "Rae", "Sol", "Tam", "Uma", "Vic", "Wren", "Xan", "Yas", "Zed"]
LAST = ["Ashdown", "Brookfield", "Carrow", "Dunmere", "Ellery", "Farrowby", "Glenholt", "Hartwell", "Ingleby", "Kestrel",
        "Larkspur", "Merrow", "Nethercott", "Oakhurst", "Pennick", "Quarry", "Rushmere", "Stellan", "Thornby", "Underhill"]
WARDS = [("W01", "Lakeside"), ("W02", "Millbrook"), ("W03", "Kingsmere"), ("W04", "Harrowfield"), ("W05", "Westcombe"), ("W06", "Elmstead")]
STREET_NAMES = ["Mill Lane", "Station Road", "Orchard Way", "Church Street", "Meadow Close", "Harbour Row", "Willow Drive", "King's Walk",
                "Beacon Hill", "Ferry Road", "Granary Court", "Heron Way", "Lantern Street", "Marsh Lane", "Nightingale Close", "Old Forge Road",
                "Pinfold Lane", "Quayside", "Rope Walk", "Saltings Way", "Tanners Row", "Upper Green", "Vicarage Lane", "Wharf Street"]
BANDS = "ABCDEFGH"
BAND_D = 2280.00
BAND_RATIO = {"A": 6 / 9, "B": 7 / 9, "C": 8 / 9, "D": 1, "E": 11 / 9, "F": 13 / 9, "G": 15 / 9, "H": 18 / 9}
TARGET = {"emergency": 24, "urgent": 240, "routine": 840, "planned": 3000}
CATEGORIES = ["plumbing", "electrical", "roofing", "heating", "joinery", "damp_mould"]
CONTRACTORS = [("ASH", "Ashby Building Services", "csv"), ("BFX", "BrightFix Maintenance", "json")]
PROVIDERS = {"CW": ("CareWell Homecare", 24.50), "HL": ("Homeline Support", 26.00)}
SUPPLIERS = ["Kestrel Fleet Services Ltd", "Merrow Office Supplies Ltd", "Oakhurst Grounds Maintenance", "Larkspur IT Solutions Ltd",
             "Thornby Waste Recycling Ltd", "Glenholt Facilities Ltd", "Pennick Legal Services LLP", "Rushmere Catering Ltd"]
CARE_REGEX_TERMS = ["care package", "care assessment", "carer visits", "personal care", "social worker"]
NOTES = {
    "council_tax": ["Asked how to set up a direct debit.", "Queried this month's instalment.", "Reported moving in; account details taken.",
                    "Asked about council tax support."],
    "housing": ["Reported a dripping tap; repair raised.", "Asked when the boiler engineer will come.", "Rent payment query.",
                "Reported mould in the bathroom; inspection requested.", "Asked about a transfer to a smaller home."],
    "care": ["Daughter called about her father's care package.", "Asked when the care assessment will be.", "Social worker to call back.",
             "Asked about changes to carer visits."],
    "waste": ["Bin not collected on Tuesday.", "Asked for a new recycling box.", "Garden waste subscription query."],
    "other": ["Pothole outside number 4.", "Asked for opening hours.", "Street light out."],
}


def money(x: float) -> str:
    return f"{x:.2f}"


def landed(domain, system, table, day, filename, hour=6):
    return f"landing/{domain}/{system}/{table}/y_{day:%Y}/m_{day:%m}/d_{day:%d}/h_{hour:02d}/{filename}"


def at(d: date, h: int, m: int = 0) -> datetime:
    return datetime(d.year, d.month, d.day) + timedelta(hours=h, minutes=m)


def iso(t) -> str:
    return t.isoformat(sep="T") if isinstance(t, datetime) else (t.isoformat() if t else "")


def month_start(d: date) -> date:
    return d.replace(day=1)


def working_days_after(d: date, n: int) -> date:
    while n:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


class Writer:
    def __init__(self, root):
        self.root, self.files = root, []

    def path(self, rel):
        p = os.path.join(self.root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        self.files.append(rel)
        return p

    def csv(self, rel, header, rows):
        with open(self.path(rel), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(header)
            w.writerows(rows)

    def text(self, rel, body):
        with open(self.path(rel), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)

    def jsonl(self, rel, recs):
        self.text(rel, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))

    def json(self, rel, recs):
        self.text(rel, json.dumps(recs, ensure_ascii=False, indent=1) + "\n")


def by_day(rows, day_of):
    out = defaultdict(list)
    for r in rows:
        out[day_of(r)].append(r)
    return sorted(out.items())


#: The date dimension's columns, as gold_dim_date's model names them. Its rows come from Core's
#: calendar generator (the contract's external_logic); the seed only gives the load a header.
DIM_DATE_COLUMNS = ("date_key full_date year month day day_of_week day_of_year day_name day_abbrev month_name "
                    "month_abbrev quarter year_quarter year_month iso_year iso_week iso_weekday is_weekend "
                    "is_business_day is_holiday holiday_name is_month_start is_month_end is_quarter_start "
                    "is_quarter_end is_year_start is_year_end fiscal_year fiscal_quarter fiscal_month "
                    "fiscal_year_quarter").split()


def _write_dim_date_seed(out: str) -> None:
    """The header-only file gold_dim_date loads before its generator fills it. On Databricks the
    orchestrator's seed step writes it; a local run (the demo refresh) needs it landed here."""
    folder = os.path.join(out, "landing", "reference", "internal", "dim_date_seed")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "dim_date_seed.csv"), "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerow(DIM_DATE_COLUMNS)


def generate(scale: str, out: str, seed: int, end: date | None = None) -> dict:
    """``end``: the last day of data (the demo refresh passes today); None keeps 1 Oct to 30 Nov 2026."""
    global START, END
    START, END = set_end(end)
    cfg = SCALES[scale]
    rng = random.Random(seed)
    W = Writer(out)
    days = [START + timedelta(days=i) for i in range((END - START).days + 1)]
    mondays = [d for d in days if d.weekday() == 0]
    planted, must_pass = {}, {}

    # ------------------------------------------------------------ places
    streets = [(f"ST{i + 1:03d}", STREET_NAMES[i % len(STREET_NAMES)] + ("" if i < len(STREET_NAMES) else f" {i // len(STREET_NAMES) + 1}"),
                WARDS[i % 6][0]) for i in range(max(24, cfg["properties"] // 50))]
    props = []
    for i in range(cfg["properties"]):
        st = streets[i % len(streets)]
        ward_n = int(st[2][1:])
        commercial = rng.random() < 0.03
        props.append(dict(uprn=f"99{100001 + i:010d}", line1=f"{i // len(streets) + 1} {st[1]}", line2="", town="Lakeford",
                          postcode=f"LC{ward_n} {rng.randint(1, 9)}{rng.choice('ABDEFGHJ')}{rng.choice('LNPQRSTU')}",
                          street=st[0], ward=st[2], type="commercial" if commercial else rng.choice(["house", "house", "flat", "bungalow"]),
                          residential=not commercial, council=False, band=rng.choices(BANDS, [18, 22, 22, 15, 10, 7, 4, 2])[0]))
    # households
    homes = [p for p in props if p["residential"]]
    people, pid = [], 0
    occupied = {}
    for p in homes:
        if rng.random() < 0.08:
            continue
        n = rng.choices([1, 2, 3, 4], [35, 45, 15, 5])[0]
        occupied[p["uprn"]] = []
        for k in range(n):
            pid += 1
            dob = date(rng.randint(1940, 2006), rng.randint(1, 12), rng.randint(1, 28))
            person = dict(resident_id=f"RES-{pid:06d}", elector_id=f"EL-{pid:06d}", first=rng.choice(FIRST), last=rng.choice(LAST), dob=dob,
                          uprn=p["uprn"], phone=f"07700 900{pid % 1000:03d}", email=f"resident{pid}@example.test")
            people.append(person)
            occupied[p["uprn"]].append(person)
    occ_uprns = sorted(occupied)
    pmap = {p["uprn"]: p for p in props}

    # ------------------------------------------------------------ housing: tenancies
    council = rng.sample(occ_uprns, cfg["tenancies"])
    tenancies, tn = [], 0
    for u in sorted(council):
        pmap[u]["council"] = True
        tn += 1
        tenancies.append(dict(ref=f"TEN-{tn:05d}", uprn=u, resident=occupied[u][0]["resident_id"], start=date(rng.randint(2005, 2025), rng.randint(1, 12), 1),
                              end=None, rent=round(rng.uniform(95, 140), 2), pay=rng.choices(["full", "part", "none"], [85, 10, 5])[0]))
    # re-lets: a tenancy ended in October, the home re-let a few days later (status change kept, never deleted)
    relet = []
    for t in tenancies[: max(4, cfg["tenancies"] // 30)]:
        tn += 1
        old = dict(t, ref=f"TEN-{tn:05d}", end=D(2026, 10, 14), resident=f"RES-9{tn:05d}", pay="full")
        t["start"] = D(2026, 10, 19)
        relet.append(old)
    all_tenancies = tenancies + relet
    # rewrite property files now council homes are known
    for d in mondays:
        W.csv(landed("places", "address_register", "property", d, f"property_{d:%Y%m%d}.csv"),
              ["uprn", "address_line1", "address_line2", "town", "postcode", "street_code", "ward_code", "property_type", "is_residential",
               "council_owned", "created_on", "retired_on"],
              [[p["uprn"], p["line1"], p["line2"], p["town"], p["postcode"], p["street"], p["ward"], p["type"], str(p["residential"]).lower(),
                str(p["council"]).lower(), "1998-04-01", ""] for p in props])
        W.csv(landed("places", "address_register", "street", d, f"street_{d:%Y%m%d}.csv"), ["street_code", "street_name", "town", "ward_code"],
              [[s[0], s[1], "Lakeford", s[2]] for s in streets])
        W.csv(landed("places", "address_register", "ward", d, f"ward_{d:%Y%m%d}.csv"), ["ward_code", "ward_name"], [list(w) for w in WARDS])
    # street works (XML, weekly)
    permits = []
    for i in range(40 * max(1, cfg["properties"] // 1200)):
        s0 = rng.choice(days)
        permits.append(dict(permit_id=f"PRM-{i + 1:05d}", street_code=rng.choice(streets)[0],
                            promoter=rng.choice(["Lakeford Water", "Vale Gas Networks", "Northam Fibre", "LakeCouncil Highways"]),
                            works_type=rng.choice(["minor", "standard", "major"]), start_date=s0.isoformat(),
                            end_date=(s0 + timedelta(days=rng.randint(1, 20))).isoformat(), status="planned"))
    for d in mondays:
        week = [p for p in permits if d <= date.fromisoformat(p["start_date"]) < d + timedelta(days=7)] or permits[:1]
        body = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<Permits>\n" + "".join(
            "  <Permit>" + "".join(f"<{k}>{escape(v)}</{k}>" for k, v in p.items()) + "</Permit>\n" for p in week) + "</Permits>\n"
        W.text(landed("places", "street_works", "street_work", d, f"permits_{d:%Y%m%d}.xml"), body)

    # ------------------------------------------------------------ residents: electoral register and CRM
    electors = list(people)
    leavers = []
    for i, u in enumerate(rng.sample(occ_uprns, 20)):
        pid += 1
        leavers.append(dict(resident_id=f"RES-{pid:06d}", elector_id=f"EL-{pid:06d}", first=rng.choice(FIRST), last=rng.choice(LAST),
                            dob=date(rng.randint(1950, 2004), 5, 5), uprn=u, left=START + timedelta(days=rng.randint(0, 30))))
    W.csv(landed("residents", "electoral_register", "elector", START, f"register_{S('2026-10')}.csv"),
          ["elector_id", "uprn", "first_name", "last_name", "date_of_birth", "registered_on", "left_on", "open_register"],
          [[e["elector_id"], e["uprn"], e["first"], e["last"], e["dob"].isoformat(), f"{S('2019-04-01')}", "", str(rng.random() < 0.4).lower()]
           for e in electors])
    W.csv(landed("residents", "electoral_register", "elector", D(2026, 11, 1), f"register_{S('2026-11')}.csv"),
          ["elector_id", "uprn", "first_name", "last_name", "date_of_birth", "registered_on", "left_on", "open_register"],
          [[e["elector_id"], e["uprn"], e["first"], e["last"], e["dob"].isoformat(), f"{S('2019-04-01')}", e["left"].isoformat(), "false"] for e in leavers])
    res_rows = [[p["resident_id"], p["first"], p["last"], p["dob"].isoformat(), p["uprn"], f"{pmap[p['uprn']]['line1']}, {pmap[p['uprn']]['postcode']}",
                 p["phone"], p["email"], f"{S('2024-01-01T09:00:00')}", f"{S('2026-10-01T06:00:00')}"] for p in people]
    W.csv(landed("residents", "contact_crm", "resident", START, f"resident_{S('2026-10-01')}.csv"),
          ["resident_id", "first_name", "last_name", "date_of_birth", "uprn", "address_text", "phone", "email", "created_at", "updated_at"], res_rows)

    # ------------------------------------------------------------ revenues: accounts, liable people, discounts, disregards
    multi = [u for u in occ_uprns if len(occupied[u]) == 2 and u not in council]
    p1_unbilled = multi[0]                      # planted 1
    p2_twice = multi[1]                         # planted 2
    p3_spd_two_adults = multi[2]                # planted 3
    mp_student = multi[3]                       # must pass: student disregard
    accounts, an = [], 0
    for u in occ_uprns:
        if u == p1_unbilled:
            continue
        an += 1
        accounts.append(dict(ref=f"CT-{an:06d}", uprn=u, opened=date(rng.randint(2010, 2025), rng.randint(1, 12), 1), closed=None,
                             method=rng.choice(["direct_debit", "direct_debit", "cash"]), liable=occupied[u][:2],
                             pay=rng.choices(["full", "part", "none"], [88, 6, 6])[0]))
    an += 1
    dup = dict(ref=f"CT-{an:06d}", uprn=p2_twice, opened=D(2026, 10, 12), closed=None, method="cash", liable=occupied[p2_twice][1:2], pay="full")
    accounts.append(dup)
    closed_accounts = []
    for u in rng.sample(occ_uprns, 15):
        an += 1
        closed_accounts.append(dict(ref=f"CT-{an:06d}", uprn=u, opened=D(2015, 4, 1), closed=START + timedelta(days=rng.randint(0, 20)),
                                    method="direct_debit", liable=[], pay="none"))
    acct_header = ["account_ref", "uprn", "opened_on", "closed_on", "status", "payment_method", "updated_at"]
    W.csv(landed("revenues", "council_tax", "ct_account", START, f"ct_account_{S('2026-10-01')}.csv"), acct_header,
          [[a["ref"], a["uprn"], a["opened"].isoformat(), "", "open", a["method"], f"{S('2026-10-01T06:00:00')}"]
           for a in accounts if a is not dup] + [[a["ref"], a["uprn"], a["opened"].isoformat(), "", "open", a["method"], f"{S('2026-10-01T06:00:00')}"]
                                                 for a in closed_accounts])
    W.csv(landed("revenues", "council_tax", "ct_account", dup["opened"], f"ct_account_{dup['opened']}.csv"), acct_header,
          [[dup["ref"], dup["uprn"], dup["opened"].isoformat(), "", "open", dup["method"], at(dup["opened"], 11).isoformat()]])
    for d, grp in by_day(closed_accounts, lambda a: a["closed"]):
        W.csv(landed("revenues", "council_tax", "ct_account", d, f"ct_account_{d}_closed.csv"), acct_header,
              [[a["ref"], a["uprn"], a["opened"].isoformat(), a["closed"].isoformat(), "closed", a["method"], at(d, 17).isoformat()] for a in grp])
    W.csv(landed("revenues", "council_tax", "ct_liable_person", START, f"ct_liable_person_{S('2026-10-01')}.csv"),
          ["account_ref", "person_seq", "first_name", "last_name", "date_of_birth", "liable_from", "liable_to"],
          [[a["ref"], k + 1, p["first"], p["last"], p["dob"].isoformat(), a["opened"].isoformat(), ""] for a in accounts for k, p in enumerate(a["liable"])])
    discounts, dn = {}, 0
    disc_rows = []
    for a in accounts:
        adults = len(occupied[a["uprn"]])
        spd = adults == 1 or a["uprn"] in (p3_spd_two_adults, mp_student)
        if a is dup:
            spd = False
        if spd:
            dn += 1
            discounts[a["ref"]] = [("single_person", 25.0)]
            disc_rows.append([f"DSC-{dn:06d}", a["ref"], "single_person", "25", "2024-04-01", ""])
        elif rng.random() < 0.02:
            dn += 1
            discounts[a["ref"]] = [("disabled_band_reduction", 11.11)]
            disc_rows.append([f"DSC-{dn:06d}", a["ref"], "disabled_band_reduction", "11.11", "2023-04-01", ""])
    W.csv(landed("revenues", "council_tax", "ct_discount", START, f"ct_discount_{S('2026-10-01')}.csv"),
          ["discount_id", "account_ref", "discount_type", "percent", "valid_from", "valid_to"], disc_rows)
    student = occupied[mp_student][1]
    acc_by_uprn = {a["uprn"]: a for a in accounts if a is not dup}
    dis_rows = [["DIS-000001", acc_by_uprn[mp_student]["ref"], student["elector_id"], "full_time_student", "STU-CERT-4471", f"{S('2026-09-20')}", f"{S('2027-06-30')}"]]
    for i, u in enumerate([u for u in occ_uprns if len(occupied[u]) >= 3][:5]):
        dis_rows.append([f"DIS-{i + 2:06d}", acc_by_uprn[u]["ref"], occupied[u][2]["elector_id"], "carer", f"CARER-{i + 1:04d}", "2025-01-01", ""])
    W.csv(landed("revenues", "council_tax", "ct_disregard", START, f"ct_disregard_{S('2026-10-01')}.csv"),
          ["disregard_id", "account_ref", "elector_id", "reason", "evidence_ref", "valid_from", "valid_to"], dis_rows)

    # valuation list: full list, then band changes effective 1 November
    changes = {u: rng.choice([b for b in BANDS if b != pmap[u]["band"]]) for u in rng.sample([p["uprn"] for p in homes], 10)}

    def fw(u, band, eff, reason, ref):
        line = f"VB{u}{band}{eff:%Y%m%d}{reason:<20.20}{ref:<17.17}"
        assert len(line) == 60
        return line

    def fw_file(rel, lines):
        W.text(rel, "\n".join([f"{'HD' + 'LAKECOUNCIL VALUATION LIST':<60}"] + lines + [f"{'TR' + str(len(lines)).zfill(8):<60}"]) + "\n")

    fw_file(landed("revenues", "valuation_list", "valuation_band", START, f"valuation_{S('2026-10')}.txt"),
            [fw(p["uprn"], p["band"], D(1993, 4, 1), "compiled_list", f"VL-{i + 1:07d}") for i, p in enumerate(props)])
    fw_file(landed("revenues", "valuation_list", "valuation_band", D(2026, 11, 1), f"valuation_{S('2026-11')}.txt"),
            [fw(u, b, D(2026, 11, 1), "band_review", f"VC-{i + 1:07d}") for i, (u, b) in enumerate(sorted(changes.items()))])

    def band_at(u, m):
        return changes[u] if (u in changes and m >= D(2026, 11, 1)) else pmap[u]["band"]

    # benefits: council tax support
    claims, cn = [], 0
    for a in accounts:
        if rng.random() < 0.08:
            cn += 1
            recv = D(2026, 8, rng.randint(1, 28)) if rng.random() < 0.7 else rng.choice(days)
            decided = recv + timedelta(days=rng.randint(5, 25)) if recv < D(2026, 9, 1) else None
            decision = (rng.choice(["awarded", "awarded", "awarded", "refused"]) if decided else "pending")
            claims.append(dict(id=f"CTS-{cn:05d}", acct=a["ref"], res=a["liable"][0]["resident_id"] if a["liable"] else "", recv=recv,
                               decided=decided, decision=decision, award=round(rng.uniform(4, 25), 2) if decision == "awarded" else 0.0))
    support = {c["acct"]: c["award"] for c in claims if c["decision"] == "awarded"}
    W.csv(landed("revenues", "benefits", "support_claim", START, f"support_claim_{S('2026-10-01')}.csv"),
          ["claim_id", "account_ref", "resident_id", "received_on", "decided_on", "decision", "weekly_award"],
          [[c["id"], c["acct"], c["res"], c["recv"].isoformat(), c["decided"].isoformat() if c["decided"] else "", c["decision"],
            money(c["award"]) if c["award"] else ""] for c in claims])
    evid = [c for c in claims if c["recv"] >= START]
    for c in evid:
        write_text_pdf(W.path(landed("revenues", "benefits", "support_evidence", c["recv"], f"evidence_{c['id']}.pdf")),
                       ["LakeCouncil council tax support - evidence received", f"Claim: {c['id']}", "Evidence type: Payslip",
                        f"Monthly income: GBP {money(rng.uniform(600, 1800))}", f"Issued: {(c['recv'] - timedelta(days=7)).isoformat()}",
                        "Synthetic document. LakeCouncil is fictional."])

    # bills and payments
    bills, payments, bn, payn = [], [], 0, 0
    for a in accounts:
        for m in (D(2026, 10, 1), D(2026, 11, 1)):
            if a["opened"] > m:   # the duplicate account opened mid-October: billed from November
                continue
            band = band_at(a["uprn"], m)
            gross = round(BAND_D * BAND_RATIO[band] / 12, 2)
            disc = round(sum(gross * pct / 100 for _, pct in discounts.get(a["ref"], [])), 2)
            sup = min(round(support.get(a["ref"], 0) * 52 / 12, 2), round(gross - disc, 2))
            net = round(gross - disc - sup, 2)
            bn += 1
            bills.append(dict(id=f"BIL-{bn:07d}", acct=a["ref"], month=m, band=band, gross=gross, disc=disc, sup=sup, net=net))
            share = {"full": 1.0, "part": 0.5, "none": 0.0}[a["pay"]]
            if share and net > 0:
                payn += 1
                paid_on = m + timedelta(days=0 if a["method"] == "direct_debit" else rng.randint(2, 20))
                payments.append(dict(id=f"PAY-{payn:07d}", acct=a["ref"], paid_on=paid_on, amount=round(net * share, 2),
                                     method="direct_debit" if a["method"] == "direct_debit" else rng.choice(["card", "bank_transfer", "cash"])))
    for d, grp in by_day(bills, lambda b: b["month"]):
        W.csv(landed("revenues", "council_tax", "ct_bill", d, f"ct_bill_{d:%Y-%m}.csv"),
              ["bill_id", "account_ref", "period_month", "band", "gross_charge", "discount_amount", "support_amount", "net_charge", "issued_on"],
              [[b["id"], b["acct"], b["month"].isoformat(), b["band"], money(b["gross"]), money(b["disc"]), money(b["sup"]), money(b["net"]),
                b["month"].isoformat()] for b in grp])
    for d, grp in by_day(payments, lambda p: p["paid_on"]):
        W.csv(landed("revenues", "payments", "ct_payment", d, f"ct_payment_{d}.csv"),
              ["payment_id", "account_ref", "paid_on", "amount", "method", "reference"],
              [[p["id"], p["acct"], p["paid_on"].isoformat(), money(p["amount"]), p["method"], p["acct"]] for p in grp])

    # ------------------------------------------------------------ housing: tenancies, rent
    ten_header = ["tenancy_ref", "uprn", "resident_id", "start_date", "end_date", "status", "weekly_rent", "updated_at"]
    W.csv(landed("housing", "housing_management", "tenancy", START, f"tenancy_{S('2026-10-01')}.csv"), ten_header,
          [[t["ref"], t["uprn"], t["resident"], (t["start"] if t["start"] < START else D(2019, 6, 1)).isoformat(), "", "active", money(t["rent"]),
            f"{S('2026-10-01T06:00:00')}"] for t in tenancies if t["start"] < START] +
          [[t["ref"], t["uprn"], t["resident"], f"{S('2016-03-01')}", "", "active", money(t["rent"]), f"{S('2026-10-01T06:00:00')}"] for t in relet])
    W.csv(landed("housing", "housing_management", "tenancy", D(2026, 10, 14), f"tenancy_{S('2026-10-14')}.csv"), ten_header,
          [[t["ref"], t["uprn"], t["resident"], f"{S('2016-03-01')}", t["end"].isoformat(), "ended", money(t["rent"]), f"{S('2026-10-14T16:00:00')}"] for t in relet])
    W.csv(landed("housing", "housing_management", "tenancy", D(2026, 10, 19), f"tenancy_{S('2026-10-19')}.csv"), ten_header,
          [[t["ref"], t["uprn"], t["resident"], t["start"].isoformat(), "", "active", money(t["rent"]), f"{S('2026-10-19T09:00:00')}"]
           for t in tenancies if t["start"] >= START])
    charges, rpays, chn, rpn = [], [], 0, 0
    for t in all_tenancies:
        for wk in mondays:
            if wk < t["start"] or (t["end"] and wk > t["end"]):
                continue
            chn += 1
            charges.append(dict(id=f"RC-{chn:07d}", ten=t["ref"], week=wk, amount=t["rent"]))
            share = {"full": 1.0, "part": 0.8, "none": 0.0}[t["pay"]]
            if share:
                rpn += 1
                rpays.append(dict(id=f"RP-{rpn:07d}", ten=t["ref"], paid_on=min(END, wk + timedelta(days=rng.randint(0, 3))),
                                  amount=round(t["rent"] * share, 2), method=rng.choice(["direct_debit", "universal_credit", "card", "cash"])))
    for d, grp in by_day(charges, lambda c: c["week"]):
        W.csv(landed("housing", "housing_management", "rent_charge", d, f"rent_charge_{d}.csv"), ["charge_id", "tenancy_ref", "week_start", "amount"],
              [[c["id"], c["ten"], c["week"].isoformat(), money(c["amount"])] for c in grp])
    for d, grp in by_day(rpays, lambda p: p["paid_on"]):
        W.csv(landed("housing", "housing_management", "rent_payment", d, f"rent_payment_{d}.csv"),
              ["payment_id", "tenancy_ref", "paid_on", "amount", "method"],
              [[p["id"], p["ten"], p["paid_on"].isoformat(), money(p["amount"]), p["method"]] for p in grp])

    W.csv(landed("housing", "housing_management", "rent_adjustment", START, "entries.csv"),
          ["entry_id", "tenancy_ref", "posted_on", "entry_kind", "amount"],
          [[f"OB-{i}", t["ref"], max(START, t["start"]).isoformat(), "opening", "200.00" if i == 0 else "0.00"]
           for i, t in enumerate(all_tenancies)] +
          [["AD-1", all_tenancies[0]["ref"], END.isoformat(), "credit", "-10.00"]])
    W.csv(landed("housing", "repairs", "service_standard", START, "standards.csv"),
          ["standard_id", "priority", "effective_from", "effective_to", "milestone", "limit_hours"],
          [[f"V1-{p}", p, "2026-01-01", "", "make_safe" if p in ("emergency", "urgent") else "complete", h]
           for p, h in TARGET.items()])
    # ------------------------------------------------------------ housing: repairs and contractor updates
    W.csv(landed("housing", "repairs", "contractor", START, "contractor.csv"), ["contractor_code", "contractor_name", "update_format"],
          [list(c) for c in CONTRACTORS] + [["INT", "Council team", "internal"]])
    active_homes = sorted(t["uprn"] for t in tenancies)
    ten_by_uprn = {t["uprn"]: t["ref"] for t in tenancies}
    damp_homes = active_homes[: max(8, len(active_homes) // 18)]
    planted_humid = active_homes[-1]                         # planted 8: humid, no case
    inspected_dry = active_homes[len(damp_homes): len(damp_homes) + 4]
    jobs, jn = [], 0

    def job(uprn, cat, pri, reported, hours, pause=0.0, reason="", status=None, contractor=None):
        nonlocal jn
        jn += 1
        done = reported + timedelta(hours=hours + pause) if hours is not None else None
        st = status or ("complete" if done and done.date() <= END else "open")
        j = dict(ref=f"RJ-{jn:05d}", uprn=uprn, ten=ten_by_uprn.get(uprn, ""), cat=cat, pri=pri, target=TARGET[pri], reported=reported,
                 contractor=contractor or rng.choice(["ASH", "BFX"]), status=st, paused=pause, reason=reason,
                 completed=done if st == "complete" else None)
        jobs.append(j)
        return j

    normal_homes = [u for u in active_homes if u not in damp_homes and u != planted_humid]
    for _ in range(cfg["repairs"] - len(damp_homes) - 3):
        pri = rng.choices(["emergency", "urgent", "routine"], [15, 35, 50])[0]
        rep = at(rng.choice(days), rng.randint(7, 19), rng.randint(0, 59))
        if pri == "emergency":
            h = rng.uniform(2, 20)
        elif pri == "urgent":
            h = rng.uniform(245, 280) if rng.random() < 0.08 else rng.uniform(12, 110)
        else:
            h = rng.uniform(850, 950) if rng.random() < 0.08 else rng.uniform(48, 600)
        cat = rng.choice([c for c in CATEGORIES if c != "damp_mould"] + (["damp_mould"] if pri == "routine" else []))
        j = job(rng.choice(normal_homes), cat, pri, rep, round(h, 2))
        if j["cat"] == "damp_mould" and j["status"] != "complete":
            j["cat"] = "joinery"                              # open damp cases only where the sensors say so
        if rng.random() < 0.02 and j["status"] == "open":
            j["status"] = "cancelled"
    for u in damp_homes:                                     # open damp and mould cases
        job(u, "damp_mould", "urgent", at(rng.choice(days[:40]), 10), None, status="open")
    p4 = job(normal_homes[0], "plumbing", "emergency", at(D(2026, 11, 3), 9), 30.0)   # planted 4: emergency done in 30 h
    p5 = job(normal_homes[1], "electrical", "routine", at(D(2026, 10, 6), 11), 200.0)  # planted 5: complete, no contractor completion
    mp_pause = job(normal_homes[2], "heating", "emergency", at(D(2026, 10, 20), 8), 18.0, pause=20.0, reason="tenant_appointment")
    next(j for j in jobs if j["status"] == "complete" and j["cat"] == "heating")["contractor"] = "INT"
    job_header = ["job_ref", "uprn", "tenancy_ref", "category", "priority", "target_hours", "reported_at", "contractor_code", "status", "paused_hours",
                  "pause_reason", "completed_at", "updated_at"]
    events = []
    for j in jobs:
        events.append((j["reported"], j, "open" if j["status"] != "cancelled" else "cancelled", None))
        if j["paused"]:
            events.append((j["reported"] + timedelta(hours=2), j, "paused", None))
        if j["status"] == "complete":
            events.append((j["completed"], j, "complete", j["completed"]))
    for d, grp in by_day(events, lambda e: e[0].date()):
        W.csv(landed("housing", "repairs", "repair_job", d, f"repair_job_{d}.csv", hour=18), job_header,
              [[j["ref"], j["uprn"], j["ten"], j["cat"], j["pri"], j["target"], iso(j["reported"]), j["contractor"], st,
                money(j["paused"]) if (j["paused"] and st != "open") else "0.00", j["reason"] if (j["paused"] and st != "open") else "",
                iso(done) if done else "", iso(ts)] for ts, j, st, done in sorted(grp, key=lambda e: (e[0], e[1]["ref"]))])
    snapshot = at(END, 23, 59)
    details = []
    for j in jobs:
        attended = min(j["reported"] + timedelta(hours=1), j["completed"] or snapshot)
        safe = j["completed"] if j["pri"] in ("emergency", "urgent") else None
        details.append([j["ref"], "internal" if j["contractor"] == "INT" else "external",
                        "" if j["status"] == "cancelled" else iso(attended), iso(safe) if safe else "", iso(snapshot)])
    W.csv(landed("housing", "repairs", "work_order_detail", END, "details.csv"),
          ["job_ref", "delivery_method", "attended_at", "made_safe_at", "as_of_at"], details)
    ash, bfx, un = [], [], 0
    for j in jobs:
        if j["status"] == "cancelled" or j["contractor"] == "INT":
            continue
        ups = [("attended", j["reported"] + timedelta(hours=min(1.5, (j["completed"] - j["reported"]).total_seconds() / 7200) if j["completed"] else 3))]
        if j["status"] == "complete" and j is not p5:
            ups.append(("completed", j["completed"]))
        for kind, ts in ups:
            un += 1
            land = min(END, ts.date() + timedelta(days=rng.randint(0, 3)))   # late: reported days afterwards
            if j["contractor"] == "ASH":
                ash.append((land, [f"ASU-{un:07d}", j["ref"], kind, iso(ts), f"ASH-T{rng.randint(1, 9)}", ""]))
            else:
                bfx.append((land, {"eventId": f"BFX-{un:07d}", "workOrder": j["ref"],
                                   "eventType": {"attended": "ON_SITE", "completed": "JOB_COMPLETE"}[kind], "occurredAt": iso(ts),
                                   "engineer": f"BFX-E{rng.randint(1, 9)}", "comment": ""}))
    for d, grp in by_day(ash, lambda x: x[0]):
        W.csv(landed("housing", "contractor_updates", "ashby_update", d, f"ashby_{d}.csv", hour=20),
              ["update_id", "job_ref", "update_type", "update_time", "operative", "notes"], [r for _, r in grp])
    for d, grp in by_day(bfx, lambda x: x[0]):
        W.json(landed("housing", "contractor_updates", "brightfix_update", d, f"brightfix_{d}.json", hour=20), [r for _, r in grp])

    # damp inspections (PDF)
    inspections, inn = [], 0
    damp_jobs = {j["uprn"]: j for j in jobs if j["cat"] == "damp_mould" and j["status"] == "open"}
    for u in damp_homes + inspected_dry:
        inn += 1
        dj = damp_jobs.get(u)
        day = (dj["reported"].date() + timedelta(days=3)) if dj else rng.choice(days)
        inspections.append(u)
        write_text_pdf(W.path(landed("housing", "damp_reports", "inspection", day, f"inspection_INS-{inn:04d}.pdf")),
                       ["LakeCouncil housing - damp and mould inspection", f"Inspection: INS-{inn:04d}", f"Property: {u}",
                        f"Inspected: {day.isoformat()}", f"Severity: {'high' if dj else 'low'}",
                        f"Repair: {dj['ref']}" if dj else "Repair: none raised", "Synthetic document. LakeCouncil is fictional."])

    # building sensors (NDJSON, every four hours)
    for d in days:
        recs = []
        for u in active_homes:
            humid = u in damp_homes or (u == planted_humid and d >= D(2026, 11, 1))
            for h in range(0, 24, 4):
                recs.append({"reading_id": f"SR-{u[-6:]}-{d:%Y%m%d}{h:02d}", "sensor_id": f"SEN-{u[-6:]}", "uprn": u, "read_at": iso(at(d, h)),
                             "humidity_pct": round(rng.uniform(72, 82) if humid else rng.uniform(45, 65), 1),
                             "temperature_c": round(rng.uniform(15, 22), 1)})
        W.jsonl(landed("housing", "building_sensors", "sensor_reading", d, f"readings_{d}.jsonl", hour=0), recs)

    # ------------------------------------------------------------ care
    referrals, assessments, packages = [], [], []
    for i in range(cfg["packages"] * 2):
        person = rng.choice(people)
        rid = f"REF-{i + 1:05d}"
        outcome = "assessment" if i < cfg["packages"] + cfg["packages"] // 4 else rng.choice(["signposted", "no_further_action"])
        referred = D(2026, rng.randint(4, 9), rng.randint(1, 28)) if i < cfg["packages"] else rng.choice(days)
        referrals.append([rid, f"CP-{i + 1:05d}", person["resident_id"] if rng.random() < 0.7 else "", referred.isoformat(),
                          rng.choice(["gp", "hospital", "family", "self"]), rng.choice(["fall at home", "memory loss", "discharge from hospital",
                                                                                          "carer breakdown"]), outcome])
        if outcome == "assessment":
            assessed = referred + timedelta(days=rng.randint(5, 20))
            if assessed <= END:
                eligible = i < cfg["packages"]
                assessments.append([f"ASM-{i + 1:05d}", rid, f"CP-{i + 1:05d}", assessed.isoformat(),
                                    rng.choice(["help with washing and dressing", "meal preparation", "medication prompts"]), str(eligible).lower(),
                                    f"SW-T{rng.randint(1, 5)}"])
                if eligible:
                    prov = "HL" if i % 3 == 0 else "CW"
                    packages.append(dict(ref=f"PKG-{len(packages) + 1:04d}", person=f"CP-{i + 1:05d}", prov=prov, start=assessed + timedelta(days=7),
                                         end=None, hours=float(rng.choice([5, 7.5, 10, 12.5, 15])), rate=PROVIDERS[prov][1]))
    ended_hl = next(p for p in packages if p["prov"] == "HL" and p["start"] < START)
    ended_hl["end"] = D(2026, 10, 31)                     # planted 6: Homeline invoices after this
    for p in [p for p in packages if p["prov"] == "CW" and p["start"] < START][:2]:
        p["end"] = D(2026, 10, 16)
    W.csv(landed("care", "adult_social_care", "care_referral", START, f"care_referral_{S('2026-10-01')}.csv"),
          ["referral_id", "person_id", "resident_id", "referred_on", "source", "reason", "outcome"], referrals)
    W.csv(landed("care", "adult_social_care", "assessment", START, f"assessment_{S('2026-10-01')}.csv"),
          ["assessment_id", "referral_id", "person_id", "assessed_on", "needs_summary", "eligible", "social_worker"], assessments)
    pk_header = ["package_ref", "person_id", "provider_code", "start_date", "end_date", "weekly_hours", "hourly_rate", "status", "case_note", "updated_at"]
    W.csv(landed("care", "adult_social_care", "care_package", START, f"care_package_{S('2026-10-01')}.csv"), pk_header,
          [[p["ref"], p["person"], p["prov"], p["start"].isoformat(), "", money(p["hours"]), money(p["rate"]), "active",
            "Package reviewed; no change.", f"{S('2026-10-01T06:00:00')}"] for p in packages])
    for d, grp in by_day([p for p in packages if p["end"]], lambda p: p["end"]):
        W.csv(landed("care", "adult_social_care", "care_package", d, f"care_package_{d}.csv"), pk_header,
              [[p["ref"], p["person"], p["prov"], p["start"].isoformat(), p["end"].isoformat(), money(p["hours"]), money(p["rate"]), "ended",
                "Package ended: moved to residential care.", at(d, 16).isoformat()] for p in grp])
    visits = []
    for p in packages:
        per = round(p["hours"] / 5 * 4) / 4
        for d in days:
            if d.weekday() >= 5 or d < p["start"] or (p["end"] and d > p["end"]):
                continue
            inv = per + (0.5 if rng.random() < 0.03 else 0)
            visits.append(dict(pkg=p, day=d, deliv=per, inv=inv))
    visits.append(dict(pkg=ended_hl, day=D(2026, 11, 9), deliv=2.0, inv=2.0, planted=True))
    vn = 0
    for ms, land in ((D(2026, 10, 1), D(2026, 11, 5)), (D(2026, 11, 1), END)):
        m = ms.month
        cw = [v for v in visits if (v["day"].year, v["day"].month) == (ms.year, m) and v["pkg"]["prov"] == "CW"]
        hl = [v for v in visits if (v["day"].year, v["day"].month) == (ms.year, m) and v["pkg"]["prov"] == "HL"]
        rows_cw, rows_hl = [], []
        for v in cw:
            vn += 1
            v["line"] = f"CWV-{vn:06d}"
            rows_cw.append([v["line"], v["pkg"]["ref"], v["day"].isoformat(), money(v["deliv"]), money(v["inv"]), f"CW-INV-{ms:%Y%m}"])
        for v in hl:
            vn += 1
            v["line"] = f"HLS-{vn:06d}"
            rows_hl.append([v["line"], v["pkg"]["ref"], v["day"].isoformat(), int(round(v["deliv"] * 60)), int(round(v["inv"] * 60)), f"HL{m:02d}{ms:%y}"])
        W.csv(landed("care", "care_providers", "carewell_visit", land, f"carewell_{ms:%Y-%m}.csv"),
              ["visit_id", "package_ref", "visit_date", "hours_delivered", "hours_invoiced", "invoice_ref"], rows_cw)
        W.csv(landed("care", "care_providers", "homeline_shift", land, f"homeline_{ms:%Y-%m}.csv"),
              ["ShiftRef", "PackageID", "ShiftDate", "MinutesWorked", "MinutesBilled", "InvoiceNo"], rows_hl)

    # ------------------------------------------------------------ residents: contacts, requests, complaints, web forms
    services = ["council_tax", "housing", "care", "waste", "other"]
    contacts = []
    for i in range(cfg["contacts"]):
        svc = rng.choices(services, [35, 25, 10, 20, 10])[0]
        person = rng.choice(people)
        contacts.append([f"CON-{i + 1:07d}", person["resident_id"], svc, rng.choice(["phone", "phone", "email", "visit", "web"]),
                         iso(at(rng.choice(days), rng.randint(8, 17), rng.randint(0, 59))), f"{svc.upper()}-TEAM", rng.choice(NOTES[svc])])
    p9 = contacts[7]
    p9[2], p9[5] = "housing", "HOUSING-TEAM"
    p9[6] = "Tenant says her carer visits twice a day and the care package went up after the care assessment."   # planted 9
    for d, grp in by_day(contacts, lambda c: c[4][:10]):
        W.csv(landed("residents", "contact_crm", "contact", date.fromisoformat(d), f"contact_{d}.csv", hour=22),
              ["contact_id", "resident_id", "service", "channel", "contacted_at", "agent_team", "notes"], grp)
    requests = []
    for i in range(cfg["requests"]):
        opened = at(rng.choice(days), rng.randint(8, 17))
        closed = opened + timedelta(hours=rng.uniform(0.2, 240)) if rng.random() < 0.92 else None
        if closed and closed.date() > END:
            closed = None
        fcr = bool(closed) and rng.random() < 0.7
        requests.append(dict(id=f"REQ-{i + 1:07d}", res=rng.choice(people)["resident_id"], uprn=rng.choice(occ_uprns),
                             svc=rng.choices(services, [35, 25, 10, 20, 10])[0], kind=rng.choice(["information", "service_request", "report"]),
                             ch=rng.choice(["phone", "email", "visit", "web"]), opened=opened, closed=closed, fcr=fcr,
                             n=1 if fcr else (rng.randint(2, 4) if closed else ""), status="closed" if closed else "open"))
    req_header = ["request_id", "resident_id", "uprn", "service", "request_type", "channel", "opened_at", "closed_at", "contacts_to_resolve",
                  "resolved_first_contact", "status"]
    ev = [(r["opened"].date(), r, False) for r in requests] + [(r["closed"].date(), r, True) for r in requests if r["closed"]]
    for d, grp in by_day(ev, lambda e: e[0]):
        W.csv(landed("residents", "contact_crm", "request", d, f"request_{d}.csv", hour=22), req_header,
              [[r["id"], r["res"], r["uprn"], r["svc"], r["kind"], r["ch"], iso(r["opened"]), iso(r["closed"]) if c else "", r["n"] if c else "",
                str(r["fcr"]).lower() if c else "false", "closed" if c else "open"] for _, r, c in grp])
    complaints = []
    for i in range(cfg["complaints"]):
        recv = rng.choice(days)
        due = working_days_after(recv, 10)
        resp = None
        if rng.random() < 0.88:
            resp = due - timedelta(days=rng.randint(0, 8)) if rng.random() < 0.8 else due + timedelta(days=rng.randint(1, 10))
            resp = max(resp, recv)
            if resp > END:
                resp = None
        complaints.append([f"CMP-{i + 1:05d}", rng.choice(people)["resident_id"], rng.choice(services), 1, recv.isoformat(), due.isoformat(),
                           resp.isoformat() if resp else "", str(rng.random() < 0.4).lower()])
    W.csv(landed("residents", "contact_crm", "complaint", END, f"complaint_{END}.csv"),
          ["complaint_id", "resident_id", "service", "stage", "received_on", "due_on", "responded_on", "upheld"], complaints)
    forms = []
    for i in range(cfg["forms"]):
        p = pmap[rng.choice(occ_uprns)]
        picked = rng.random() < 0.7
        text = f"{p['line1']}, {p['postcode']}"
        if not picked:
            text = rng.choice([text, text.lower(), text.upper().replace(",", "")])
        forms.append({"submission_id": f"WEB-{i + 1:06d}", "event_type": "submitted",
                      "form_type": rng.choice(["missed_bin", "pothole", "fly_tipping", "repair"]),
                      "submitted_at": iso(at(rng.choice(days), rng.randint(0, 23), rng.randint(0, 59))), "email": f"resident{i}@example.test",
                      "address_text": text, "uprn": p["uprn"] if picked else None, "details": "Reported online."})
    p7 = dict(forms[11], uprn=None, address_text="Flat 9 Quarry Heights, LC9 9ZZ")   # planted 7: no such property
    forms[11] = p7
    dup_src = forms[20]
    dup_form = dict(dup_src, submission_id=f"WEB-{cfg['forms'] + 1:06d}",
                    submitted_at=iso(datetime.fromisoformat(dup_src["submitted_at"]) + timedelta(minutes=2)))
    withdrawn = dict(dup_form, event_type="withdrawn", submitted_at=iso(datetime.fromisoformat(dup_form["submitted_at"]) + timedelta(hours=1)))
    forms += [dup_form, withdrawn]
    for d, grp in by_day(forms, lambda f: f["submitted_at"][:10]):
        hours = defaultdict(list)
        for f in grp:
            hours[int(f["submitted_at"][11:13])].append(f)
        for h, fs in sorted(hours.items()):
            W.jsonl(landed("residents", "online_forms", "form_submission", date.fromisoformat(d), f"forms_{d}T{h:02d}.jsonl", hour=h), fs)

    # ------------------------------------------------------------ environment
    rounds = []
    for k, (wc, wn) in enumerate(WARDS):
        for stream in ("refuse", "recycling"):
            rounds.append(dict(code=f"R{wc[1:]}{stream[:3].upper()}", name=f"{wn} {stream}", ward=wc, day=(k + (stream == "recycling") * 2) % 5,
                               vehicle=f"VH{len(rounds) + 1:02d}", stream=stream))
    W.csv(landed("environment", "waste_collection", "round", START, "round.csv"),
          ["round_code", "round_name", "ward_code", "collection_day", "vehicle_id", "waste_stream"],
          [[r["code"], r["name"], r["ward"], ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"][r["day"]], r["vehicle"], r["stream"]] for r in rounds])
    hh = defaultdict(list)
    for p in homes:
        hh[p["ward"]].append(p["uprn"])
    colls, missed, mn = [], [], 0
    for r in rounds:
        for d in days:
            if d.weekday() != r["day"]:
                continue
            sched = len(hh[r["ward"]])
            crew_miss = 1 if rng.random() < 0.25 else 0
            colls.append([f"COL-{r['code']}-{d:%Y%m%d}", r["code"], d.isoformat(), sched, sched - crew_miss, iso(at(d, 14, rng.randint(0, 59)))])
            n_missed = crew_miss + (1 if rng.random() < 0.15 else 0)
            for _ in range(n_missed):
                mn += 1
                missed.append([f"MB-{mn:06d}", r["code"], rng.choice(hh[r["ward"]]), d.isoformat(), iso(at(d, 17)),
                               rng.choice(["online_form", "phone", "crew"]), rng.choice(["not_out", "blocked_access", "crew_missed"])])
    for d, grp in by_day(colls, lambda c: c[2]):
        W.csv(landed("environment", "waste_collection", "collection", date.fromisoformat(d), f"collection_{d}.csv", hour=18),
              ["collection_id", "round_code", "collection_date", "households_scheduled", "households_collected", "completed_at"], grp)
    for d, grp in by_day(missed, lambda c: c[3]):
        W.csv(landed("environment", "waste_collection", "missed_bin", date.fromisoformat(d), f"missed_bin_{d}.csv", hour=18),
              ["missed_id", "round_code", "uprn", "collection_date", "reported_at", "source", "reason"], grp)
    pn = 0
    for d in days:
        recs = []
        for r in rounds:
            if d.weekday() != r["day"]:
                continue
            for k in range(20):
                pn += 1
                recs.append({"position_id": f"POS-{pn:08d}", "vehicle_id": r["vehicle"], "recorded_at": iso(at(d, 7, k * 18)),
                             "lat": round(52.6 + rng.uniform(-0.05, 0.05), 5), "lon": round(-1.1 + rng.uniform(-0.05, 0.05), 5),
                             "speed_kph": round(rng.uniform(0, 45), 1)})
        if recs:
            W.jsonl(landed("environment", "vehicle_trackers", "vehicle_position", d, f"positions_{d}.jsonl", hour=7), recs)

    # ------------------------------------------------------------ finance
    jl = []
    for i, d in enumerate(days):
        for k, svc in enumerate(["REV", "HSG", "ASC", "ENV", "CORP"]):
            jl.append([f"JNL-{i + 1:05d}", k + 1, d.isoformat(), svc, rng.choice(["5100", "5200", "5300"]), money(-rng.uniform(2000, 40000)),
                       f"{svc} spending"])
        jl.append([f"JNL-{i + 1:05d}", 6, d.isoformat(), "REV", "1100", money(rng.uniform(20000, 90000)), "Council tax income"])
    for d, grp in by_day(jl, lambda r: r[2]):
        W.csv(landed("finance", "general_ledger", "journal_entry", date.fromisoformat(d), f"journal_{d}.csv", hour=23),
              ["journal_id", "line_no", "posted_on", "service_code", "account_code", "amount", "description"], grp)
    sp = [[f"SP-{i + 1:06d}", rng.choice(SUPPLIERS), rng.choice(["REV", "HSG", "ASC", "ENV", "CORP"]), rng.choice(days).isoformat(),
           money(round(rng.lognormvariate(6.5, 1.2), 2)), rng.choice(["Supplies", "Services", "Repairs", "Professional fees"]), f"PO-{i + 1:06d}"]
          for i in range(cfg["supplier_payments"])]
    for d, grp in by_day(sp, lambda r: r[3]):
        W.csv(landed("finance", "general_ledger", "supplier_payment", date.fromisoformat(d), f"supplier_payment_{d}.csv", hour=23),
              ["payment_id", "supplier_name", "service_code", "paid_on", "amount", "expense_type", "purchase_order"], grp)

    # ------------------------------------------------------------ education, parking, children's social care, emergency response, person matching
    more = add_services(W, landed, seed, START, END, days, mondays, pmap, people, occupied, streets, leavers, accounts, tenancies, claims, referrals, packages,
                        avoid=[p1_unbilled, p2_twice, p3_spd_two_adults, mp_student, planted_humid])
    assurance = add_housing_assurance(W, landed, seed, END, sorted({t["uprn"] for t in all_tenancies}), pmap)

    # ------------------------------------------------------------ manifest
    planted = {
        "1_occupied_property_not_billed": dict(what="An occupied property with no council tax account.", keys={"uprn": p1_unbilled},
                                               rule="gold_property_billing_check: billing_status = 'missing_account'", action="flag", count=1),
        "2_two_accounts_on_one_property": dict(what="Two open council tax accounts on one property for the same dates.", keys={"uprn": p2_twice},
                                               rule="gold_property_billing_check: billing_status = 'multiple_accounts'", action="flag", count=1),
        "3_single_person_discount_with_two_adults": dict(what="A single person discount where the electoral register shows two adults.",
                                                         keys={"account_ref": acc_by_uprn[p3_spd_two_adults]["ref"]},
                                                         rule="gold_single_person_discount_check: reason = 'two_adults_on_register'", action="flag", count=1),
        "4_emergency_repair_late": dict(what="An emergency repair completed 30 hours after report, against a 24-hour target.", keys={"job_ref": p4["ref"]},
                                        rule="gold_fact_repair_job: completed_on_time = false", action="flag", count=1),
        "5_complete_without_contractor_completion": dict(what="A repair marked complete with no completion update from the contractor.",
                                                         keys={"job_ref": p5["ref"]}, rule="gold_fact_repair_job: has_contractor_completion = false",
                                                         action="flag", count=1),
        "6_care_invoiced_after_package_ended": dict(what="Homeline invoices a shift for a package that ended on 31 October.",
                                                    keys={"package_ref": ended_hl["ref"], "visit_date": f"{S('2026-11-09')}"},
                                                    rule="gold_care_invoice_check: reason = 'package_ended'", action="flag", count=1),
        "7_address_matches_no_property": dict(what="A free-text address on a web form that matches no property.", keys={"submission_id": p7["submission_id"]},
                                              rule="gold_address_match: reason = 'no_matching_property'", action="flag", count=1),
        "8_humid_home_without_damp_case": dict(what="A council home above 70% humidity for 30 days with no damp case or inspection.", keys={"uprn": planted_humid},
                                               rule="gold_damp_risk: risk_status = 'high_humidity_no_case'", action="flag", count=1),
        "9_care_notes_in_housing_contact": dict(what="A resident's care details written into a housing contact record.", keys={"contact_id": p9[0]},
                                                rule="silver_contact_crm_contact: no_care_detail_outside_care", action="quarantine", count=1),
    }
    must_pass = {
        "student_disregard_keeps_discount": dict(what="Two adults on the register, one a full-time student with a certificate: the single person discount is valid.",
                                                 keys={"account_ref": acc_by_uprn[mp_student]["ref"], "elector_id": student["elector_id"]},
                                                 expect="gold_single_person_discount_check: reason = 'valid'"),
        "paused_repair_on_time": dict(what="An emergency repair paused 20 hours for a tenant-requested appointment, 38 hours elapsed, 18 counted: on time.",
                                      keys={"job_ref": mp_pause["ref"]}, expect="gold_fact_repair_job: completed_on_time = true"),
    }
    patterns = {
        "full_reload": "address_register property, street and ward: a full copy every Monday",
        "incremental": "ct_bill, ct_payment, repair_job: new and changed rows by date",
        "change_history": f"valuation band changes effective {S('2026-11-01')} ({len(changes)} properties); {len(leavers)} electors removed from the register",
        "matching_without_a_shared_key": "gold_resident_match: residents to electors and council tax liable people by name and date of birth",
        "matching_on_reference_data": "gold_address_match: free-text addresses tied to a property reference",
        "many_layouts_one_meaning": "Ashby (CSV) and BrightFix (JSON) repair updates; CareWell (hours) and Homeline (minutes) care returns",
        "deadlines": "repairs judged against priority targets, less paused hours",
        "late_data": "contractor updates land up to 3 days after the event; care returns a month late",
        "document_extraction": f"{len(evid)} support evidence PDFs, {len(inspections)} damp inspection PDFs",
        "status_changes_kept": f"{len(relet)} tenancies ended, {len(closed_accounts)} council tax accounts closed, 3 care packages ended",
        "source_deletion": f"{withdrawn['submission_id']}: a duplicate web report withdrawn, kept with is_deleted = true",
        "privacy": "care records carry special-category tags and stay in the care domain; contact history erased after 2 years",
    }

    for into, extra in zip((planted, must_pass, patterns), more[:3]):
        into.update(extra)
    planted.update(assurance[0])

    # expected figures, computed the way the Gold SQL computes them
    paid_by = defaultdict(float)
    for p in payments:
        paid_by[(p["acct"], month_start(p["paid_on"]))] += p["amount"]
    billed = sum(b["net"] for b in bills)
    collected = sum(min(paid_by.get((b["acct"], b["month"]), 0), 10 ** 9) for b in bills)
    ch = defaultdict(float)
    for c in charges:
        ch[(c["ten"], month_start(c["week"]))] += c["amount"]
    rp = defaultdict(float)
    for p in rpays:
        rp[(p["ten"], month_start(p["paid_on"]))] += p["amount"]
    rent_charged = sum(ch.values())
    rent_paid = sum(rp.get(k, 0) for k in ch)
    done = [j for j in jobs if j["status"] == "complete"]
    on_time = [j for j in done if (j["completed"] - j["reported"]).total_seconds() / 3600 - j["paused"] <= j["target"] + 1e-9]
    pm = defaultdict(lambda: [0.0, 0.0])
    for v in visits:
        deliv = 0.0 if (v["pkg"]["end"] and v["day"] > v["pkg"]["end"]) else v["deliv"]
        k = (v["pkg"]["ref"], month_start(v["day"]))
        pm[k][0] += deliv
        pm[k][1] += v["inv"]
    gap = sum(i - d for d, i in pm.values() if i > d)
    closed_req = [r for r in requests if r["status"] == "closed"]
    answered = [c for c in complaints if c[6]]
    sched = sum(c[3] for c in colls)
    expected = {"metrics": {
        "Council tax collection rate": round(collected / billed, 6),
        "Rent collection rate": round(rent_paid / rent_charged, 6),
        "Repairs completed on time rate": round(len(on_time) / len(done), 6),
        "Homes with open damp cases": len(damp_jobs),
        "Missed bins per 100,000 collections": round(len(missed) / sched * 100000, 2),
        "First-contact resolution": round(sum(r["fcr"] for r in closed_req) / len(closed_req), 6),
        "Complaints answered on time rate": round(sum(c[6] <= c[5] for c in answered) / len(answered), 6),
        "Care hours invoiced but not delivered": round(gap, 2),
        "_supporting": {"council_tax_billed": round(billed, 2), "council_tax_collected": round(collected, 2), "rent_charged": round(rent_charged, 2),
                        "rent_paid": round(rent_paid, 2), "repairs_completed": len(done), "repairs_on_time": len(on_time), "missed_bins": len(missed),
                        "household_collections_scheduled": sched, "closed_requests": len(closed_req), "complaints_answered": len(answered),
                        "occupied_properties": len(occ_uprns), "open_ct_accounts": len(accounts)},
    }, "reconciliation": {
        "one_account_per_evidenced_home": f"{len(occ_uprns) - 2} of {len(occ_uprns)}: planted 1 and 2 are the exceptions",
        "bills_equal_charge_less_reductions": "every ct_bill row: gross_charge - discount_amount - support_amount = net_charge",
        "care_invoiced_equals_delivered": f"{round(gap, 2)} hours invoiced beyond delivered, planted 6 included",
    }}
    expected["metrics"].update(more[3])
    expected["metrics"]["_supporting"].update(more[4])
    expected["metrics"]["_supporting"].update(assurance[1])
    expected["metrics"]["Proven decent homes rate"] = round(assurance[1]["homes_proven_decent"] / assurance[1]["council_homes"], 6)
    expected["borough"] = add_borough(W, landed, START, END, props, occupied, sp)
    _write_dim_date_seed(out)
    manifest = {"blueprint": "LakeCouncil", "scale": scale, "seed": seed, "window": [START.isoformat(), END.isoformat()], "days": len(days),
                "planted": planted, "must_pass": must_pass, "patterns": patterns, "expected": expected, "files": len(W.files)}
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, indent=1, default=str)
        fh.write("\n")
    return manifest


def tree_hash(out: str) -> str:
    h = hashlib.sha256()
    for root, dirs, files in os.walk(out):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(root, f)
            h.update(os.path.relpath(p, out).replace("\\", "/").encode())
            with open(p, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scale", choices=list(SCALES), default="demo")
    ap.add_argument("--out", default="data")
    ap.add_argument("--seed", type=int, default=20261207)
    ap.add_argument("--end", default=None, help="last day of data: YYYY-MM-DD or today; default 2026-11-30")
    a = ap.parse_args()
    end = None if not a.end else (date.today() if a.end == "today" else date.fromisoformat(a.end))
    os.makedirs(a.out, exist_ok=True)
    m = generate(a.scale, a.out, a.seed, end)
    print(f"wrote {m['files']} files to {a.out} ({a.scale}, {m['days']} days); planted problems: {len(m['planted'])}")


if __name__ == "__main__":
    main()
