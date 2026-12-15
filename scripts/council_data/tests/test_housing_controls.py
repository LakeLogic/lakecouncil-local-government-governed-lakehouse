"""Exercise the actual Housing contract SQL on local fixtures. Fabric still needs a live smoke test."""
from pathlib import Path

import duckdb
import yaml
import pytest


@pytest.fixture
def db():
    with duckdb.connect() as con:
        con.execute("CREATE MACRO UNIX_TIMESTAMP(x) AS epoch(x); CREATE MACRO DATE_SUB(x,y) AS x-y")
        yield con


def query(db, dataset):
    root = Path(__file__).resolve().parents[3] / "contracts/housing"
    doc = yaml.safe_load(next(root.rglob(dataset + ".yaml")).read_text(encoding="utf8"))
    sql = doc["transformations"][0]["sql"]
    for name in ("week_start", "paid_on", "posted_on"):
        sql = sql.replace(f"TRUNC({name},'MM')", f"date_trunc('month',{name})")
    result = db.execute(sql)
    fields = [c[0] for c in result.description]
    assert fields == [f["name"] for f in doc["model"]["fields"]]
    return [dict(zip(fields, row)) for row in result.fetchall()]


def test_rent_credit_and_payment_only_period(db):
    db.execute("""
    CREATE VIEW source AS SELECT * FROM (VALUES ('T',DATE '2026-01-01',800),('T',DATE '2026-02-01',800)) t(tenancy_ref,week_start,amount);
    CREATE VIEW silver_housing_management_rent_payment AS SELECT * FROM (VALUES ('T',DATE '2026-01-02',600),
    ('T',DATE '2026-02-02',800),('T',DATE '2026-03-02',350)) t(tenancy_ref,paid_on,amount);
    CREATE VIEW silver_housing_management_rent_adjustment AS SELECT * FROM (VALUES
    ('T',DATE '2026-01-01','opening',100),('T',DATE '2026-02-03','credit',-10)) t(tenancy_ref,posted_on,entry_kind,amount)
    """)
    rows = sorted(query(db,"gold_fact_rent_monthly"),key=lambda r:r["month_start"])
    assert [(r["opening_balance"],r["closing_balance"],r["arrears"]) for r in rows] == [(100,300,300),(300,290,290),(290,-60,0)]


def test_repeat_humidity_and_gaps(db):
    db.execute("""
    CREATE VIEW source AS SELECT uprn,DATE '2026-11-01'+CAST(i AS INT) reading_date,
      NOT (uprn='ended' AND i=14) humid_day FROM range(15) t(i) CROSS JOIN
      (VALUES ('old'),('none'),('recent'),('gap'),('ended')) u(uprn) WHERE NOT(uprn='gap' AND i=8);
    CREATE VIEW silver_repairs_repair_job AS SELECT 'no_sensor' uprn,'damp_mould' category,'open' status;
    CREATE VIEW silver_damp_reports_inspection AS SELECT * FROM (VALUES
    ('old',DATE '2024-01-01'),('recent',DATE '2026-11-12')) t(uprn,inspected_date)
    """)
    assert {r["uprn"]:r["risk_status"] for r in query(db,"gold_damp_risk")} == {
        "old":"high_humidity_no_case","none":"high_humidity_no_case","recent":"inspection_review",
        "gap":"insufficient_data","ended":"ok","no_sensor":"case_open"}


def test_repairs_evidence_and_deadlines(db):
    db.execute("""
    CREATE VIEW source AS SELECT *, 'X' uprn,'heating' category,'emergency' priority,24 target_hours,
      TIMESTAMP '2026-01-01' reported_at,0 paused_hours FROM (VALUES
      ('internal','complete','INT',TIMESTAMP '2026-01-01 12:00:00'),
      ('wrong','complete','ASH',TIMESTAMP '2026-01-01 12:00:00'),
      ('negative','complete','ASH',TIMESTAMP '2025-12-31'),
      ('late','open','ASH',NULL),('safe','complete','ASH',TIMESTAMP '2026-01-03'),
      ('cancel','cancelled','ASH',NULL)) t(job_ref,status,contractor_code,completed_at);
    CREATE TABLE silver_contractor_updates_ashby_update(job_ref VARCHAR,update_type VARCHAR,update_time TIMESTAMP);
    CREATE VIEW silver_contractor_updates_brightfix_update AS SELECT 'wrong' job_ref,'completed' update_type,TIMESTAMP '2026-01-01 12:00:00' update_time;
    CREATE VIEW silver_repairs_work_order_detail AS SELECT job_ref,CASE WHEN contractor_code='INT' THEN 'internal' ELSE 'external' END delivery_method,
      TIMESTAMP '2026-01-01 01:00:00' attended_at,CASE WHEN job_ref='safe' THEN TIMESTAMP '2026-01-02' ELSE completed_at END made_safe_at,
      TIMESTAMP '2026-01-04' as_of_at FROM source;
    CREATE TABLE silver_repairs_service_standard AS SELECT 'V1' standard_id, 'emergency' priority,DATE '2026-01-01' effective_from,
      DATE '2027-01-01' effective_to,24 limit_hours,'make_safe' milestone
    """)
    def results():
        rows = query(db,"gold_fact_repair_job")
        assert len(rows)==6
        return {r["job_ref"]:r for r in rows}
    a=results()
    assert a["negative"]["completed_on_time"] is None
    assert a["internal"]["evidence_status"]=="not_required"
    assert a["wrong"]["evidence_status"]=="mismatch"
    assert a["late"]["service_status"]=="open_overdue"
    assert a["cancel"]["service_status"]=="cancelled"
    assert a["safe"]["service_status"]=="met" and not a["safe"]["completed_on_time"]
    assert a["safe"]["evidence_status"]=="missing"
    db.execute("INSERT INTO silver_contractor_updates_ashby_update VALUES ('safe','completed','2026-01-03')")
    assert results()["safe"]["evidence_status"]=="matched"
    db.execute("INSERT INTO silver_repairs_service_standard SELECT * FROM silver_repairs_service_standard")
    assert results()["safe"]["service_status"]=="invalid"

