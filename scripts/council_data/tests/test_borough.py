"""Exercise the actual portable Gold SQL using the seeded CSV files and DuckDB."""
import json
from pathlib import Path

import pytest
import yaml

from test_generators import data  # noqa: F401  shared module-scoped synthetic fixture

ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = ROOT / "contracts"
PIPELINES = ROOT / "platform/fabric/pipelines/data"


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_every_registry_is_deployed():
    def activities(name):
        return json.loads((PIPELINES / f"{name}.DataPipeline/pipeline-content.json").read_text(encoding="utf-8"))["properties"]["activities"]

    jobs = {p.name.removesuffix(".DataPipeline") for p in PIPELINES.glob("*.DataPipeline")}
    for job in jobs:
        names = [a["name"] for a in activities(job)]
        assert len(set(names)) == len(names), job
        for a in activities(job):
            assert all(dep["activity"] in names for dep in a.get("dependsOn", [])), job
    # Systems run one after another, so the order they are listed in is the order they run in.
    order = [a["name"].replace(" - ", "_", 1) for a in activities("_mesh_orchestrator") if a["type"] == "InvokePipeline"]
    systems = {}
    for path in CONTRACTS.glob("*/*/_system.yaml"):
        reg = load(path)
        key = reg["domain"] + "_" + reg["system"]
        assert key in jobs and key in order
        seen = set()
        for entry in reg["contracts"]:
            doc = load(path.parent / entry["path"])
            assert doc["dataset"] == entry["entity"]
            assert set(entry.get("depends_on", [])) <= seen
            seen.add(entry["entity"])
            systems[entry["entity"]] = key
    for path in CONTRACTS.rglob("gold_*.yaml"):
        doc = load(path)
        if doc["dataset"] in BOROUGH:
            for link in doc.get("links", []):
                assert order.index(systems[link["name"]]) <= order.index(systems[doc["dataset"]])


BOROUGH = {"gold_" + x for x in (
    "building_assets organisation_roles order_reconciliation supplier_budget household_review placement_charge_check "
    "asset_assurance premises_review premises_rate_check road_watch_timeliness "
    "planning_cases_timeliness info_request_timeliness ward_participation pay_period_review"
).split()}


def run_sql(db, dataset, source):
    doc = load(next(CONTRACTS.rglob(dataset + ".yaml")))
    db.execute(f"CREATE OR REPLACE VIEW source AS SELECT * FROM {source}")
    sql = doc["transformations"][0]["sql"]
    db.execute(f"CREATE TABLE {dataset} AS {sql}")
    fields = [f["name"] for f in doc["model"]["fields"]]
    assert [r[0] for r in db.execute(f"SELECT * FROM {dataset} LIMIT 0").description] == fields
    pk = doc["primary_key"][0]
    assert db.execute(f"SELECT COUNT(*)=COUNT(DISTINCT {pk}) FROM {dataset}").fetchone()[0]


def test_borough_sql(data):
    duckdb = pytest.importorskip("duckdb")
    out, manifest = data
    with duckdb.connect() as db:
        for path in CONTRACTS.rglob("silver_*.yaml"):
            doc = load(path)
            info = doc["info"]
            stem = doc["dataset"]
            name = stem.removeprefix("silver_" + info["system"] + "_")
            root = Path(out) / "landing" / info["domain"] / info["system"] / name
            files = [str(f) for f in root.rglob("*.csv")]
            if files and (stem == "silver_general_ledger_supplier_payment" or
                          any(t in stem for t in ("procurement_", "household_register_", "housing_options_",
                              "asset_track_", "civic_licence_", "business_rates_", "road_watch_",
                              "planning_cases_", "info_request_", "health_insight_", "people_hub_"))):
                types = {"date": "DATE", "decimal": "DECIMAL(18,2)", "integer": "INTEGER", "string": "VARCHAR"}
                columns = {field["name"]: types[field["type"]] for field in doc["model"]["fields"]}
                db.read_csv(files, header=True, columns=columns).create_view(stem)
        # A controlled master fixture isolates membership checks from the Spark matching stage.
        db.execute("CREATE TABLE gold_golden_record AS SELECT resident_id master_person_id, uprn "
                   "FROM silver_household_register_membership WHERE valid_to IS NULL")
        for name in sorted(BOROUGH):
            doc = load(next(CONTRACTS.rglob(name + ".yaml")))
            run_sql(db, name, doc["source"]["path"].split(".")[-1].replace("{silver_layer}", "silver"))
        assert db.execute("SELECT SUM(components),SUM(properties) FROM gold_building_assets").fetchone() == (3, 12)
        assert db.execute("SELECT COUNT(*) FROM gold_organisation_roles WHERE supplier_records>0 AND premises_operators>0").fetchone()[0] == 1
        expected = manifest["expected"]["borough"]
        for table, key, status in [
            ("order_reconciliation", "order_id", "duplicate_reference"),
            ("order_reconciliation", "order_id", "above_authority"),
            ("placement_charge_check", "charge_id", "outside_placement"),
            ("asset_assurance", "asset_id", "expired"),
            ("asset_assurance", "asset_id", "missing_certificate"),
            ("premises_rate_check", "premises_id", "no_account_found"),
            ("ward_participation", "observation_id", "withheld"),
            ("pay_period_review", "line_id", "outside_employment"),
        ]:
            assert db.execute(f"SELECT {key} FROM gold_{table} WHERE review_status=?", [status]).fetchall() == [(expected[status],)]
        for app in ("road_watch", "planning_cases", "info_request"):
            assert db.execute(f"SELECT review_status FROM gold_{app}_timeliness ORDER BY 1").fetchall() == [
                ("completed_late",), ("on_time",), ("overdue",)]
        assert db.execute("SELECT SUM(overdue_actions) FROM gold_premises_review").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM gold_household_review WHERE review_status='historical'").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM gold_supplier_budget WHERE remaining_gbp<0").fetchone()[0] == 1
        assert db.execute("SELECT participation_rate FROM gold_ward_participation WHERE review_status='withheld'").fetchone()[0] is None
        assert db.execute("SELECT ROUND(SUM(paid_gbp),2) FROM gold_order_reconciliation").fetchone() == db.execute(
            "SELECT ROUND(SUM(amount),2) FROM silver_general_ledger_supplier_payment").fetchone()


def test_billing_and_address_evidence():
    duckdb = pytest.importorskip("duckdb")
    with duckdb.connect() as db:
        db.execute("""
          CREATE TABLE homes AS SELECT i uprn, true is_residential, NULL retired_on FROM range(1,6) t(i);
          CREATE TABLE silver_housing_management_tenancy AS SELECT 1 uprn, 'active' status;
          CREATE TABLE silver_electoral_register_elector AS SELECT 2 uprn, NULL left_on;
          CREATE TABLE silver_council_tax_ct_account AS SELECT i uprn, i account_ref, 'open' status FROM range(2,5) t(i);
          CREATE TABLE silver_council_tax_ct_bill AS SELECT * FROM (VALUES (2,1,DATE '2026-10-01'),
            (3,2,DATE '2026-11-01'),(3,3,DATE '2026-11-01'),(4,4,DATE '2026-11-01')) t(account_ref,bill_id,period_month);
        """)
        run_sql(db, "gold_property_billing_check", "homes")
        assert [r[0] for r in db.execute("SELECT billing_status FROM gold_property_billing_check ORDER BY uprn").fetchall()] == [
            "missing_account", "missing_instalment", "multiple_instalments", "occupancy_unconfirmed", "no_evidence"]
        db.execute("""
          CREATE TABLE crm AS SELECT * FROM (VALUES ('A',1),('B',2)) t(resident_id,uprn);
          CREATE TABLE gold_person_match AS SELECT 'A' resident_id, 'contact_crm' matched_system,
            'B' matched_key, 99 match_score, 'matched' match_status, false same_address;
        """)
        run_sql(db, "gold_golden_record", "crm")
        assert db.execute("SELECT uprn,needs_review FROM gold_golden_record").fetchall() == [(None, True)]

