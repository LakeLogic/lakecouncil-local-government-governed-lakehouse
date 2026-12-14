# Synthetic data generator bundle (LakeLogic Synthetic v2)

Source: the LakeCouncil contracts in this repository (hand-built, not a Studio export)
Generator: lakelogic DataGenerator (2.9.4 when this bundle was written)

## Fidelity profile: contract-derived

This bundle ships a **deterministic seeded generator**, not synthetic rows. It was built
from the contract **schemas only** — **no production rows were read** — so it can be shared
freely: no synthetic data crosses a boundary until *you* run `generate.py` locally.

Values are contract-derived: the generator uses semantic hints from column names (email,
name, phone, address, ...) and type-correct fakes otherwise. This is NOT profile- or
sample-informed fidelity (those are later, separately-governed modes); no distribution or
value from your production data informs these fakes.

## Permanent synthetic classification

Every artifact produced by this bundle is **synthetic, permanently** (ADR-0011 decision 6:
synthetic is not the same as anonymised). Do not re-classify generated data as production.

## PII / masked columns

Columns flagged `pii` / `sensitive` in the contracts carry a `masking` strategy. Run the
generated frames through `lakelogic.DataProcessor(<contract>).run(df)` to apply masking by
construction (`redact` -> `***REDACTED***`, `hash` -> pseudonym). The generator emits
semantically-shaped fakes for these columns; it never emits a real identifier.

## Staged rollout (use synthetic BEFORE real data)

Run any exported pipeline against THIS synthetic data first, staged:
`dry_run` -> `ddl_only` -> `live` — validate the design on synthetic before pointing it at
production. Injected-invalid rows (`invalid_ratio=0.0`) let you prove your
quality gates quarantine bad rows.

## Contents

  - `generate.py` — the standalone generator (needs `pip install lakelogic`)
  - `config.json` — the pinned config (seed, rows, window, relationships)
  - `contracts/*.yaml` — the contracts (deterministically serialized, once; the canonical source of truth)

## Config

  - seed: 7
  - rows_per_table: 100
  - invalid_ratio: 0.0
  - window: 2026-11-01T00:00:00 .. 2026-12-01T00:00:00

This bundle gives every table plain contract-shaped rows. For the council story (planted problems, reconciliation, expected metric figures) use `scripts/council_data/` instead.

## Tables (Bronze; Silver and Gold are built from them)

  - bronze_address_register_property
  - bronze_address_register_street
  - bronze_address_register_ward
  - bronze_adult_social_care_assessment
  - bronze_adult_social_care_care_package
  - bronze_adult_social_care_care_referral
  - bronze_benefits_support_claim
  - bronze_building_sensors_sensor_reading
  - bronze_care_providers_carewell_visit
  - bronze_care_providers_homeline_shift
  - bronze_childrens_social_care_child_plan
  - bronze_childrens_social_care_child_referral
  - bronze_contact_crm_complaint
  - bronze_contact_crm_contact
  - bronze_contact_crm_request
  - bronze_contact_crm_resident
  - bronze_contractor_updates_ashby_update
  - bronze_contractor_updates_brightfix_update
  - bronze_council_tax_ct_account
  - bronze_council_tax_ct_bill
  - bronze_council_tax_ct_discount
  - bronze_council_tax_ct_disregard
  - bronze_council_tax_ct_liable_person
  - bronze_electoral_register_elector
  - bronze_emergency_response_affected_property
  - bronze_emergency_response_incident
  - bronze_emergency_response_welfare_check
  - bronze_general_ledger_journal_entry
  - bronze_general_ledger_supplier_payment
  - bronze_housing_management_rent_charge
  - bronze_housing_management_rent_payment
  - bronze_housing_management_tenancy
  - bronze_online_forms_form_submission
  - bronze_parking_permits_permit
  - bronze_payments_ct_payment
  - bronze_penalty_charges_pcn_payment
  - bronze_penalty_charges_penalty_charge
  - bronze_pupil_records_attendance
  - bronze_pupil_records_ehc_plan
  - bronze_pupil_records_pupil
  - bronze_repairs_contractor
  - bronze_repairs_repair_job
  - bronze_school_admissions_application
  - bronze_school_admissions_school
  - bronze_street_works_street_work
  - bronze_valuation_list_valuation_band
  - bronze_vehicle_trackers_vehicle_position
  - bronze_waste_collection_collection
  - bronze_waste_collection_missed_bin
  - bronze_waste_collection_round
