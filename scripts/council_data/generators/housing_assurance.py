"""Housing assurance: stock condition surveys, fire risk assessments and the remedial actions they raise.

Why this exists: regulators judge a landlord on whether it knows the condition of every home, whether its homes meet the
Decent Homes Standard, and whether safety actions are completed on time and tracked. A published judgement in April 2026
(Basildon, C4) named exactly these: inaccurate information about the condition of homes, delays in health and safety
actions, and a backlog of about 4,600 fire safety remedial actions needing better tracking. These two systems give the
blueprint that shape of problem, at the blueprint's own (synthetic) scale.

The state of the data depends on the calendar date, not on where the window starts, so the picture IMPROVES as days pass:
an improvement programme starts on PROGRAMME_START and works through the survey backlog and the overdue actions over about
four months, while a little new trouble keeps arriving (surveys going past five years, new actions slipping). Running the
generator for an earlier --end date therefore shows the worse past, which is how the demo's history is backfilled.

Drawn from its own random stream, so the files written before it keep the same bytes for the same seed.
"""
from __future__ import annotations

import random
from datetime import date, timedelta

PROGRAMME_START = date(2026, 11, 1)      # the improvement programme begins; before it, the backlog grows
CURRENT_SURVEY_DAYS = 5 * 365            # a survey older than five years is no longer current
HORIZON = date(2029, 12, 31)            # every record is drawn up to here, then cut at --end, so the records never depend on --end
DUE_DAYS = {"high": 30, "medium": 90, "low": 180}
SURVEYORS = ["A. Okafor", "J. Brennan", "S. Malik", "R. Whitlock", "Ashby Building Services", "Lakeford Surveying"]
ASSESSORS = ["Lakeford Fire Consultancy", "N. Varga", "Ashby Building Services"]
OWNERS = ["Building Safety Team", "Repairs North", "Repairs South", "Ashby Building Services", "BrightFix Maintenance"]
ELEMENTS = ["roof", "windows", "kitchen", "bathroom", "heating", "electrics", "doors"]


def _r(rng: random.Random, a: int, b: int) -> int:
    return rng.randint(a, b)


def add_housing_assurance(W, landed, seed: int, end: date, homes: list[str], pmap: dict) -> tuple[dict, dict]:
    """Writes the files as at `end`. Returns (planted, supporting): what the rules should find, and the counts behind it."""
    rng = random.Random(seed + 2)
    P0 = PROGRAMME_START

    # ------------------------------------------------------------ stock condition surveys
    surveys, sn = [], 0

    def survey(uprn, on, recorded=True):
        nonlocal sn
        sn += 1
        fail = rng.random() < 0.09
        surveys.append(dict(survey_ref=f"SCS-{sn:06d}", uprn=uprn, surveyed_on=on, surveyor=rng.choice(SURVEYORS),
                            decent_homes=("fail" if fail else "pass") if recorded else "",
                            worst_element=rng.choice(ELEMENTS) if fail else "", snapshot_date=end))

    backlog = set(rng.sample(homes, max(1, round(len(homes) * 0.20))))
    for u in homes:
        if u in backlog:
            # an old survey, or none at all; most are re-surveyed by the programme, some are not reached yet
            if rng.random() < 0.7:
                survey(u, P0 - timedelta(days=_r(rng, 1900, 3200)), recorded=rng.random() > 0.15)
            if rng.random() < 0.8:
                survey(u, P0 + timedelta(days=_r(rng, 7, 130)))
        else:
            # surveyed within the last five years, measured from the programme start, so some go stale as time passes
            last = P0 - timedelta(days=_r(rng, 60, CURRENT_SURVEY_DAYS + 40))
            survey(u, last, recorded=rng.random() > 0.04)
            if rng.random() < 0.6:
                survey(u, last + timedelta(days=CURRENT_SURVEY_DAYS + _r(rng, -20, 45)))
    surveys = [s for s in surveys if s["surveyed_on"] <= end]
    surveys.sort(key=lambda s: s["survey_ref"])
    W.csv(landed("housing", "stock_condition", "condition_survey", end, f"condition_survey_{end:%Y%m%d}.csv"),
          ["survey_ref", "uprn", "surveyed_on", "surveyor", "decent_homes", "worst_element", "snapshot_date"],
          [[s["survey_ref"], s["uprn"], s["surveyed_on"].isoformat(), s["surveyor"], s["decent_homes"], s["worst_element"],
            s["snapshot_date"].isoformat()] for s in surveys]
          # one visit typed up before its date was agreed: Bronze lands it as sent, Silver holds it
          + [["SCS-900001", homes[0], "TBC", SURVEYORS[0], "pass", "", end.isoformat()]])

    latest = {}
    for s in sorted(surveys, key=lambda s: s["surveyed_on"]):
        if s["decent_homes"]:          # a survey with no result fails the silver check, so it cannot count
            latest[s["uprn"]] = s
    no_current = sorted(u for u in homes if u not in latest or (end - latest[u]["surveyed_on"]).days > CURRENT_SURVEY_DAYS)
    not_recorded = sum(1 for s in surveys if not s["decent_homes"])

    # ------------------------------------------------------------ fire risk assessments and remedial actions
    blocks = sorted({pmap[u]["street"] for u in homes})
    fras, actions, fn, an = [], [], 0, 0
    for b in blocks:
        on = P0 - timedelta(days=_r(rng, 0, 360))
        first = True
        while on <= HORIZON:
            fn += 1
            ref = f"FRA-{fn:05d}"
            level = rng.choices(["tolerable", "moderate", "substantial"], [45, 40, 15])[0]
            fras.append(dict(fra_ref=ref, building_ref=f"BLD-{b}", assessed_on=on, risk_level=level, assessor=rng.choice(ASSESSORS)))
            for _ in range(_r(rng, 3, 9) if first else _r(rng, 1, 4)):
                an += 1
                risk = rng.choices(["high", "medium", "low"], [20, 50, 30])[0]
                raised = on + timedelta(days=_r(rng, 0, 5))
                due = raised + timedelta(days=DUE_DAYS[risk])
                before = raised < P0
                # before the programme most actions ran late; after it, few do
                late = rng.random() < (0.65 if before else 0.15)
                closed = due + timedelta(days=_r(rng, 10, 320)) if late else raised + timedelta(days=_r(rng, 5, DUE_DAYS[risk] - 1))
                if before and closed > P0 and rng.random() < 0.8:
                    closed = min(closed, P0 + timedelta(days=_r(rng, 10, 140)))     # the programme catches up on the backlog
                if not before and rng.random() < 0.05:
                    closed = date.max                                               # a few new actions stall
                owner = "" if risk == "high" and rng.random() < (0.3 if before else 0.03) else rng.choice(OWNERS)
                # evidence missing at closure; the programme goes back and attaches most of it
                missing = rng.random() < (0.22 if before else 0.03)
                found = P0 + timedelta(days=_r(rng, 20, 150)) if missing and rng.random() < 0.75 else date.max
                actions.append(dict(action_ref=f"FA-{an:06d}", fra_ref=ref, building_ref=f"BLD-{b}", risk=risk, raised_on=raised,
                                    due_on=due, owner=owner, closed=closed, missing=missing, found=found))
            first = False
            on += timedelta(days=365)
    W.csv(landed("housing", "fire_safety", "fire_risk_assessment", end, f"fire_risk_assessment_{end:%Y%m%d}.csv"),
          ["fra_ref", "building_ref", "assessed_on", "risk_level", "assessor", "snapshot_date"],
          [[f["fra_ref"], f["building_ref"], f["assessed_on"].isoformat(), f["risk_level"], f["assessor"], end.isoformat()] for f in fras])
    fras = [f for f in fras if f["assessed_on"] <= end]
    actions = [a for a in actions if a["raised_on"] <= end]
    for a in actions:
        is_closed = a["closed"] <= end
        a["status"] = "closed" if is_closed else "open"
        a["closed_on"] = a["closed"] if is_closed else None
        has_evidence = is_closed and (not a["missing"] or a["found"] <= end)
        a["evidence_ref"] = f"EVD-{a['action_ref'][3:]}" if has_evidence else ""
    W.csv(landed("housing", "fire_safety", "fire_action", end, f"fire_action_{end:%Y%m%d}.csv"),
          ["action_ref", "fra_ref", "building_ref", "risk", "raised_on", "due_on", "owner", "status", "closed_on", "evidence_ref",
           "snapshot_date"],
          [[a["action_ref"], a["fra_ref"], a["building_ref"], a["risk"], a["raised_on"].isoformat(), a["due_on"].isoformat(), a["owner"],
            a["status"], a["closed_on"].isoformat() if a["closed_on"] else "", a["evidence_ref"], end.isoformat()] for a in actions])

    overdue = [a for a in actions if a["status"] == "open" and a["due_on"] < end]
    planted = {
        "h1_homes_without_current_survey": dict(
            what="Council homes whose last stock condition survey is more than five years old, or which have none.",
            rule="gold_fact_home_condition: no_current_survey", action="flag", count=len(no_current)),
        "h2_decent_homes_not_recorded": dict(
            what="Stock condition surveys with no Decent Homes result.",
            rule="silver_stock_condition_condition_survey: decent_homes_recorded", action="quarantine", count=not_recorded),
        "h6_survey_date_sent_as_text": dict(
            what="One survey date sent as text (TBC), not a date. Bronze lands it as text; Silver holds it.",
            rule="silver_stock_condition_condition_survey: surveyed_on cannot be cast to date", action="quarantine", count=1,
            keys={"survey_ref": "SCS-900001"}),
        "h3_overdue_fire_actions": dict(
            what="Fire safety remedial actions still open after their due date.",
            rule="gold_fact_fire_action: overdue_actions", action="flag", count=len(overdue)),
        "h4_high_risk_action_without_owner": dict(
            what="High risk fire actions with no one responsible.",
            rule="gold_fact_fire_action: high_risk_without_owner", action="flag",
            count=sum(1 for a in actions if a["risk"] == "high" and not a["owner"] and a["status"] == "open")),
        "h5_closed_without_evidence": dict(
            what="Fire actions marked closed with no completion evidence.",
            rule="gold_fact_fire_action: closed_without_evidence", action="flag",
            count=sum(1 for a in actions if a["status"] == "closed" and not a["evidence_ref"])),
    }
    supporting = {"council_homes": len(homes), "homes_proven_decent": sum(1 for u in homes if latest.get(u, {}).get("decent_homes") == "pass"),
                  "homes_with_a_result": len([u for u in homes if u in latest]), "condition_surveys": len(surveys), "fire_risk_assessments": len(fras),
                  "fire_actions": len(actions), "fire_actions_overdue_high_risk": sum(1 for a in overdue if a["risk"] == "high")}
    return planted, supporting
