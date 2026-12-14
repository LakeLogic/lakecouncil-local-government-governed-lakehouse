# LakeCouncil service catalogue

The application names are fictional labels. Follow a name to its technical registry, then open a contract to see fields, keys and rules. A registry can represent a pair of providers supplying different layouts. The 36 source registries, three derived products, calendar and publication feed make 41 registries.

## Start with a decision

| Question | Gold output | What to check in the demo |
| --- | --- | --- |
| Did a repeated invoice inflate spending? | `gold_order_reconciliation` | PO-000001 has two invoice entries sharing a reference. Payments are aggregated separately. PO-000002 exceeds its authorised amount. |
| Which service exceeded its supplier budget? | `gold_supplier_budget` | Housing (HSG) is £100 over the exercise budget. This excludes non-supplier costs. |
| Can two applications refer to the same organisation? | `gold_organisation_roles` | An approved crosswalk links the catering supplier to a food premises operator. A similar name alone is insufficient. |
| Can we explain an address change? | `gold_household_review` | M-OLD is a previous membership. A closed period must not trigger a current-address conflict. |
| Was a night charged after a placement ended? | `gold_placement_charge_check` | N1 covers the final night. N2 falls on the departure date and needs review. |
| Which blocks need maintenance follow-up? | `gold_building_assets`, `gold_asset_assurance` | Two blocks share 12 units and three components. L1 has an expired certificate, H1 has none and L2 has a renewal. |
| Is a business missing from rates records? | `gold_premises_rate_check`, `gold_premises_review` | F0 has an overdue action and no matching active account. Check the evidence before contacting the operator. |
| Which cases missed their target? | `gold_road_watch_timeliness`, `gold_planning_cases_timeliness`, `gold_info_request_timeliness` | C1 is overdue, C2 completed on target and C3 completed late in each service. |
| Can we show a participation rate? | `gold_ward_participation` | W0 is withheld. Counts below five on either side suppress the rate. This is an illustrative rule. |
| Was pay earned within employment? | `gold_pay_period_review` | P1 is outside employment. Payment date alone cannot establish this. |

The borough exercises use a fixed snapshot at 30 November 2026. The council generator writes the expected identifiers to `manifest.json` under `expected.borough`. Running the generic seed produces unrelated sample values. Small edge-case fixtures stay fixed across scales. Supplier transactions, households and premises scale with the original generator.

## Application and asset inventory

The source column lists the entities entering Bronze and Silver. Gold names omit the common `gold_` prefix. Adult and children's care retain separate registries in the existing care catalog. Highways has a separate infrastructure catalog. Review permissions independently of the logical structure.

| Domain | Application or product | Role | Source entities | Gold outputs |
| --- | --- | --- | --- | --- |
| asset_management | [AssetTrack](../contracts/asset_management/asset_track/_system.yaml) | Source | `asset`, `inspection`, `building`, `building_unit` | `asset_assurance`, `building_assets` |
| care | [CarePath](../contracts/care/adult_social_care/_system.yaml) | Source | `care_referral`, `assessment`, `care_package` | `fact_care_package_monthly`, `care_invoice_check`, `dim_provider`, `care_flag` |
| care | [CareWell and HomeLine](../contracts/care/care_providers/_system.yaml) | Source | `carewell_visit`, `homeline_shift` | none |
| care | [ChildFirst](../contracts/care/childrens_social_care/_system.yaml) | Source | `child_referral`, `child_plan` | `fact_child_referral`, `child_plan_review_check` |
| corporate_services | [InfoRequest](../contracts/corporate_services/info_request/_system.yaml) | Source | `request` | `info_request_timeliness` |
| education | [PupilTrack](../contracts/education/pupil_records/_system.yaml) | Source | `pupil`, `attendance`, `ehc_plan` | `fact_attendance_monthly`, `fact_ehc_plan` |
| education | [SchoolPlace](../contracts/education/school_admissions/_system.yaml) | Source | `school`, `application` | `dim_school`, `fact_school_application` |
| emergency | [CivicAlert](../contracts/emergency/emergency_response/_system.yaml) | Source | `incident`, `affected_property`, `welfare_check` | `fact_emergency_incident`, `emergency_priority_home` |
| environment | [FleetTrack](../contracts/environment/vehicle_trackers/_system.yaml) | Source | `vehicle_position` | `fact_vehicle_day` |
| environment | [WasteWorks](../contracts/environment/waste_collection/_system.yaml) | Source | `round`, `collection`, `missed_bin` | `fact_collection` |
| finance | [CivicFinance](../contracts/finance/general_ledger/_system.yaml) | Source | `journal_entry`, `supplier_payment` | `fact_spend` |
| finance | [Open spending feed](../contracts/finance/open_data/_system.yaml) | Publication | none | `spend_over_500` |
| finance | [ProcureFlow](../contracts/finance/procurement/_system.yaml) | Source | `supplier`, `purchase_order`, `invoice`, `budget`, `organisation_role` | `order_reconciliation`, `supplier_budget`, `organisation_roles` |
| finance | [Council returns](../contracts/finance/statutory_reporting/_system.yaml) | Derived | none | `statutory_return` |
| housing | [HomeSense](../contracts/housing/building_sensors/_system.yaml) | Source | `sensor_reading` | `fact_home_conditions_daily` |
| housing | [Ashby and BrightFix](../contracts/housing/contractor_updates/_system.yaml) | Source | `ashby_update`, `brightfix_update` | none |
| housing | [HealthyHomes](../contracts/housing/damp_reports/_system.yaml) | Source | `inspection` | `damp_risk` |
| housing | [HomeManager](../contracts/housing/housing_management/_system.yaml) | Source | `tenancy`, `rent_charge`, `rent_payment` | `fact_rent_monthly` |
| housing | [Housing Options](../contracts/housing/housing_options/_system.yaml) | Source | `placement`, `night_charge` | `placement_charge_check` |
| housing | [RepairWorks](../contracts/housing/repairs/_system.yaml) | Source | `repair_job`, `contractor` | `fact_repair_job`, `dim_contractor` |
| infrastructure | [RoadWatch](../contracts/infrastructure/road_watch/_system.yaml) | Source | `defect` | `road_watch_timeliness` |
| parking | [ParkPermit](../contracts/parking/parking_permits/_system.yaml) | Source | `permit` | `fact_parking_permit` |
| parking | [CivicEnforce](../contracts/parking/penalty_charges/_system.yaml) | Source | `penalty_charge`, `pcn_payment` | `fact_penalty_charge` |
| places | [Address Register](../contracts/places/address_register/_system.yaml) | Source | `property`, `street`, `ward` | `dim_property`, `dim_ward` |
| places | [StreetWorks](../contracts/places/street_works/_system.yaml) | Source | `street_work` | none |
| planning | [Planning Cases](../contracts/planning/planning_cases/_system.yaml) | Source | `application` | `planning_cases_timeliness` |
| public_health | [HealthInsight](../contracts/public_health/health_insight/_system.yaml) | Source | `ward_indicator` | `ward_participation` |
| reference | [Council calendar](../contracts/reference/internal/_system.yaml) | Calendar | none | `dim_date` |
| regulatory_services | [CivicLicence](../contracts/regulatory_services/civic_licence/_system.yaml) | Source | `premises`, `inspection` | `premises_review` |
| residents | [CivicConnect](../contracts/residents/contact_crm/_system.yaml) | Source | `resident`, `contact`, `request`, `complaint` | `dim_resident`, `fact_request`, `fact_complaint` |
| residents | [Electoral register](../contracts/residents/electoral_register/_system.yaml) | Source | `elector` | none |
| residents | [Resident master](../contracts/residents/golden_record/_system.yaml) | Derived | none | `person_match`, `golden_record` |
| residents | [Household Register](../contracts/residents/household_register/_system.yaml) | Source | `membership` | `household_review` |
| residents | [MyCouncil](../contracts/residents/online_forms/_system.yaml) | Source | `form_submission` | `address_match` |
| revenues | [BenefitFlow](../contracts/revenues/benefits/_system.yaml) | Source | `support_claim`, `support_evidence` | `fact_support_claim` |
| revenues | [CivicRates](../contracts/revenues/business_rates/_system.yaml) | Source | `rate_account` | `premises_rate_check` |
| revenues | [CivicRevenues](../contracts/revenues/council_tax/_system.yaml) | Source | `ct_account`, `ct_liable_person`, `ct_discount`, `ct_disregard`, `ct_bill` | `resident_match`, `property_billing_check`, `fact_ct_account_monthly`, `single_person_discount_check` |
| revenues | [Evidence review](../contracts/revenues/fraud_prevention/_system.yaml) | Derived | none | `fraud_check` |
| revenues | [PayCollect](../contracts/revenues/payments/_system.yaml) | Source | `ct_payment` | none |
| revenues | [Valuation register](../contracts/revenues/valuation_list/_system.yaml) | Source | `valuation_band` | none |
| workforce | [PeopleHub](../contracts/workforce/people_hub/_system.yaml) | Source | `employment`, `pay_line` | `pay_period_review` |

## Adapting the examples

Replace fictional feeds with extracts mapped to the declared keys. Confirm who owns each source, what the dates mean and which roles can inspect exceptions. Keep local identifiers stable when display names change. Reconcile a sample manually before using outputs for decisions.

The organisation crosswalk is supplied explicitly. The household register records declared membership, including effective dates. It does not infer household membership from a common address. Historical periods use an inclusive final day. Temporary placements use an exclusive departure date.

The planning, highways and information request examples only check recorded service targets. The health example uses aggregates. The workforce example covers regular earnings only. No live council connection, automated eligibility decision, statutory certification or complete payroll system is implied.
