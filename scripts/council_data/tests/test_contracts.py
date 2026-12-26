"""The contracts and the generator must agree: every Bronze contract has files to read, every landed column is a declared
field, every agreed metric has exactly one owning contract, no landing path names a workspace, personal data is classified,
care data is special category and stays in the care domain, and Gold holds no names or contact details."""
import csv
import glob
import json
import os
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from generators.generate import generate  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
CONTRACTS = REPO / "contracts"
AGREED_METRICS = ["Council tax collection rate", "Rent collection rate", "Repairs completed on time rate", "Homes with open damp cases",
                  "Missed bins per 100,000 collections", "First-contact resolution", "Complaints answered on time rate",
                  "Care hours invoiced but not delivered", "School attendance rate", "EHC plans issued within 20 weeks rate",
                  "Children's referrals decided within one working day rate", "Penalty charge payment rate",
                  "Duplicate resident records merged", "Claims for fraud review", "Priority homes not reached in an emergency", "Proven decent homes rate"]
DOMAINS = {"residents", "places", "revenues", "housing", "care", "education", "parking", "emergency", "environment", "finance", "reference", 'asset_management', 'regulatory_services', 'infrastructure', 'public_health', 'planning', 'workforce', 'corporate_services'}
DIRECT_IDENTIFIERS = {"first_name", "last_name", "email", "phone", "date_of_birth", "address_text"}
PERSON_KEYS = {"resident_id", "elector_id", "person_id", "master_person_id", "child_id", "child_ref", "pupil_ref", "vehicle_reg"}
CARE_FIELDS = {"reason", "needs_summary", "case_note"}


def contracts(layer=None):
    out = []
    for p in sorted(CONTRACTS.rglob("*.yaml")):
        if p.name.startswith("_"):
            continue
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        if layer is None or doc["info"]["target_layer"] == layer:
            out.append((p, doc))
    return out


@pytest.fixture(scope="module")
def landing(tmp_path_factory):
    out = str(tmp_path_factory.mktemp("council"))
    generate("demo", out, 20261207)
    return out


def test_registered_domains():
    assert {p.name for p in CONTRACTS.iterdir() if p.is_dir()} == DOMAINS


def test_every_metric_name_has_exactly_one_owning_contract():
    owners = defaultdict(list)
    for _p, doc in contracts():
        for m in doc.get("metrics") or []:
            owners[m["name"]].append(doc["dataset"])
    assert not {k: v for k, v in owners.items() if len(v) > 1}
    assert not [m for m in AGREED_METRICS if m not in owners]


def test_ratio_metrics_name_metrics_of_the_same_contract():
    for p, doc in contracts():
        names = {m["name"] for m in doc.get("metrics") or []}
        for m in doc.get("metrics") or []:
            if m.get("type") == "ratio":
                assert m["numerator"] in names and m["denominator"] in names, (p.name, m["name"])


def test_landing_paths_name_no_workspace():
    want = "abfss://{project_root}@onelake.dfs.fabric.microsoft.com/{domain_catalog_prefix}_{domain}.Lakehouse/Files/landing/{system}"
    for p in CONTRACTS.rglob("_system.yaml"):
        for env in yaml.safe_load(p.read_text(encoding="utf-8"))["environments"].values():
            assert env["landing_path"] == want, p


def test_personal_data_is_classified_wherever_it_appears():
    for p, doc in contracts():
        for f in doc["model"]["fields"]:
            if f["name"] in DIRECT_IDENTIFIERS | PERSON_KEYS:
                assert f.get("pii") is True and f.get("classification"), (p.name, f["name"])


def test_contracts_holding_names_or_contact_details_are_restricted():
    for p, doc in contracts():
        if {f["name"] for f in doc["model"]["fields"]} & DIRECT_IDENTIFIERS:
            assert doc["compliance"]["sensitivity"] in ("Restricted", "PII", "Confidential"), p.name


def test_care_needs_are_special_category_and_stay_in_care():
    for p, doc in contracts():
        for f in doc["model"]["fields"]:
            if f["name"] in CARE_FIELDS and doc["info"]["domain"] == "care" and doc["info"]["target_layer"] != "gold":
                assert f.get("sensitive") and f.get("phi"), (p.name, f["name"])
        if doc["info"]["domain"] != "care":
            names = {f["name"] for f in doc["model"]["fields"]}
            assert not names & {"needs_summary", "case_note", "person_id"}, p.name
            text = p.read_text(encoding="utf-8")
            assert "adult_social_care" not in text and "childrens_social_care" not in text, p.name


def test_care_retention_is_eight_years_after_care_ends():
    for p, doc in contracts("silver"):
        if doc["info"]["domain"] == "care" and doc["info"]["system"] == "adult_social_care":
            assert doc["compliance"]["retention"]["period"] == "P8Y" and doc["compliance"]["retention"]["starts"] == "relationship_ended", p.name


def test_childrens_social_care_is_kept_25_years_after_the_case_closes():
    for p, doc in contracts("silver"):
        if doc["info"]["system"] == "childrens_social_care":
            assert doc["compliance"]["retention"]["period"] == "P25Y" and doc["compliance"]["retention"]["starts"] == "relationship_ended", p.name


def test_gold_holds_no_names_or_contact_details():
    for p, doc in contracts("gold"):
        assert not {f["name"] for f in doc["model"]["fields"]} & DIRECT_IDENTIFIERS, p.name


def _landing_dir(out, doc):
    table = doc["source"]["path"].split("{landing_root}/", 1)[1].split("/")[0]
    return os.path.join(out, "landing", doc["info"]["domain"], doc["info"]["system"], table)


def _files(out, doc):
    return sorted(glob.glob(os.path.join(_landing_dir(out, doc), "y_*", "m_*", "d_*", "h_*", "*")))


def test_every_bronze_contract_has_files_to_read(landing):
    for p, doc in contracts("bronze"):
        assert _files(landing, doc), p.name


def test_landed_columns_are_the_contract_fields(landing):
    for p, doc in contracts("bronze"):
        fmt, declared, files = doc["source"]["format"], [f["name"] for f in doc["model"]["fields"]], _files(landing, doc)
        if fmt == "csv":
            for f in files:
                with open(f, encoding="utf-8", newline="") as fh:
                    assert next(csv.reader(fh)) == declared, (p.name, f)
        elif fmt == "ndjson":
            keys = set()
            for f in files[:40]:
                keys |= {k for line in open(f, encoding="utf-8") if line.strip() for k in json.loads(line)}
            assert keys == set(declared), (p.name, keys ^ set(declared))
        elif fmt == "json":
            assert set(json.load(open(files[0], encoding="utf-8"))[0]) == set(declared), p.name
        elif fmt == "xml":
            tag = doc["source"]["options"]["row_tag"]
            for f in files:
                for el in ET.parse(f).getroot().iter(tag):
                    assert [c.tag for c in el] == declared, (p.name, f)
        elif fmt == "fixed_width":
            length = doc["source"]["options"]["record_length"]
            ranges = sorted(f["range"] for f in doc["model"]["fields"])
            assert ranges[0][0] == 0 and ranges[-1][1] == length and all(a[1] == b[0] for a, b in zip(ranges, ranges[1:])), p.name
            for f in files:
                lines = open(f, encoding="utf-8").read().splitlines()
                assert all(len(ln) == length for ln in lines), (p.name, f)
                assert lines[0].startswith("HD") and lines[-1].startswith("TR"), (p.name, f)
        else:
            assert fmt == "pdf", (p.name, fmt)


def test_every_system_with_sources_lands_data(landing):
    for p in CONTRACTS.rglob("_system.yaml"):
        reg = yaml.safe_load(p.read_text(encoding="utf-8"))
        # A system lands files when one of its contracts reads them: every bronze, plus the date
        # dimension's header-only seed (Gold, filled by Core's calendar generator).
        reads_landing = any(e["layer"] == "bronze" for e in reg["contracts"]) or any(
            "type: landing" in c.read_text(encoding="utf-8") for c in p.parent.rglob("contracts/*/*.yaml"))
        assert reads_landing == os.path.isdir(os.path.join(landing, "landing", reg["domain"], reg["system"])), p


def test_the_manifest_gives_a_figure_for_every_agreed_metric(landing):
    figures = json.load(open(os.path.join(landing, "manifest.json"), encoding="utf-8"))["expected"]["metrics"]
    assert sorted(k for k in figures if not k.startswith("_")) == sorted(AGREED_METRICS)


def test_every_planted_rule_names_a_rule_or_field_in_its_contract(landing):
    planted = json.load(open(os.path.join(landing, "manifest.json"), encoding="utf-8"))["planted"]
    by_name = {doc["dataset"]: doc for _, doc in contracts()}
    for key, p in planted.items():
        dataset, rule = p["rule"].split(": ", 1)
        doc = by_name[dataset]
        quality = doc.get("quality") or {}
        names = [r.get("name") for r in (quality.get("row_rules") or []) + (quality.get("dataset_rules") or [])] + [f["name"] for f in doc["model"]["fields"]]
        assert rule.split(" ")[0] in names, (key, rule)
