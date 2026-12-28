# LakeCouncil: a governed local government lakehouse on Microsoft Fabric

**Can the council show that every home has current inspection evidence, and who answers for the gaps?**

LakeCouncil is a fictional English council. It shows how services that share no common system can still describe, check and join their data.

Every table has an executable data contract holding its schema, owner, personal data flags, quality rules and service levels. The same file tells an AI agent what the data means and tells the pipeline how to run it. A row that breaks a rule is quarantined with the rule it broke.

LakeCouncil is fictional and all data is synthetic. Nothing here is any real council's data, file layout or policy. Every check is a prompt for a person, never a decision.

|  |  |
| --- | --- |
| Domains | 18: Residents, Places, Revenues, Housing, Care, Education, Parking, Emergency, Environment, Finance, Asset Management, Corporate Services, Infrastructure, Planning, Public Health, Regulatory Services, Workforce, Reference |
| Systems | 43, each with a `_system.yaml` registry |
| Contracts | 213: 79 Bronze, 79 Silver, 55 Gold |
| Data products | 32, each owned by one domain |
| Sources | CSV, JSON, XML, a fixed-width valuation list, and PDF documents |
| Storage | One lakehouse per domain, with quarantine and run log tables |
| Delivery | Fabric data pipelines, one per system, and shared notebooks |
| Runtime | [LakeLogic Core](https://github.com/LakeLogic/LakeLogic) 2.12.0 or later, spec in [Open Lakehouse Contract](https://github.com/LakeLogic/open-lakehouse-contract) |

## The business it describes

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lakecouncil_ontology_dark.svg">
  <img alt="LakeCouncil business ontology: 12 concepts; Tenancy, Property, Resident, Council tax account and Repair job have the most links" src="docs/images/lakecouncil_ontology_light.svg" width="760">
</picture>

*The core business concepts, how they relate and the domain that owns each one. Circle size shows how many Silver contracts hold each one. The [business case](docs/business-case.md) defines each one.*

See [Housing controls and test cases](docs/housing-controls.md) before running the extended example.

## Source systems

| Domain | System | What it sends |
| --- | --- | --- |
| Residents | Contact crm | complaint, contact, request, resident |
| Residents | Electoral register | elector |
| Residents | Golden record | Nothing: it is built from the other systems |
| Residents | Household register | membership |
| Residents | Online forms | form submission |
| Places | Address register | property, street, ward |
| Places | Street works | street work |
| Revenues | Benefits | support claim, support evidence |
| Revenues | Business rates | rate account |
| Revenues | Council tax | ct account, ct bill, ct discount, ct disregard, ct liable person |
| Revenues | Fraud prevention | Nothing: it is built from the other systems |
| Revenues | Payments | ct payment |
| Revenues | Valuation list | valuation band |
| Housing | Building sensors | sensor reading |
| Housing | Contractor updates | ashby update, brightfix update |
| Housing | Damp reports | inspection |
| Housing | Fire safety | fire action, fire risk assessment |
| Housing | Housing management | rent adjustment, rent charge, rent payment, tenancy |
| Housing | Housing options | night charge, placement |
| Housing | Repairs | contractor, repair job, service standard, work order detail |
| Housing | Stock condition | condition survey |
| Care | Adult social care | assessment, care package, care referral |
| Care | Care providers | carewell visit, homeline shift |
| Care | Childrens social care | child plan, child referral |
| Education | Pupil records | attendance, ehc plan, pupil |
| Education | School admissions | application, school |
| Parking | Parking permits | permit |
| Parking | Penalty charges | pcn payment, penalty charge |
| Emergency | Emergency response | affected property, incident, welfare check |
| Environment | Vehicle trackers | vehicle position |
| Environment | Waste collection | collection, missed bin, round |
| Finance | General ledger | journal entry, supplier payment |
| Finance | Open data | Nothing: it is built from the other systems |
| Finance | Procurement | budget, invoice, organisation role, purchase order, supplier |
| Finance | Statutory reporting | Nothing: it is built from the other systems |
| Asset Management | Asset track | asset, building, building unit, inspection |
| Corporate Services | Info request | request |
| Infrastructure | Road watch | defect |
| Planning | Planning cases | application |
| Public Health | Health insight | ward indicator |
| Regulatory Services | Civic licence | inspection, premises |
| Workforce | People hub | employment, pay line |
| Reference | Internal | Nothing: it is built from the other systems |

## Data products

| Product | Domain | What it answers | Tables |
| --- | --- | --- | --- |
| Property and Ward Register | Places | Every property, its street and its ward. | `gold_dim_property`, `gold_dim_ward` |
| Resident Identity | Residents | One record per person, with the score behind every match. | `gold_dim_resident`, `gold_person_match`, `gold_golden_record` |
| Contact and Complaints | Residents | What residents asked for, how long it took, and complaints answered on time. | `gold_fact_request`, `gold_fact_complaint` |
| Address Matching | Residents | The property each web form was tied to, or why none was. | `gold_address_match` |
| Household Membership | Residents | Declared household members whose address differs from the resident record. | `gold_household_review` |
| Council Tax Accounts | Revenues | What each account was billed and paid, support claims, and discounts worth checking. | `gold_fact_ct_account_monthly`, `gold_fact_support_claim`, `gold_single_person_discount_check`, `gold_resident_match` |
| Property and Premises Checks | Revenues | Properties, claims and businesses whose records disagree, with the reason. | `gold_property_billing_check`, `gold_fraud_check`, `gold_premises_rate_check` |
| Rent Accounts | Housing | Rent charged, paid and owed on each tenancy each month. | `gold_fact_rent_monthly` |
| Housing Repairs | Housing | Whether each repair met its target, and whether the contractor reported it. | `gold_fact_repair_job`, `gold_dim_contractor` |
| Home Damp Risk | Housing | Homes humid for weeks, and whether anyone has looked. | `gold_damp_risk`, `gold_fact_home_conditions_daily` |
| Home Condition | Housing | Whether each council home is proven to meet the Decent Homes Standard. | `gold_fact_home_condition` |
| Fire Safety Actions | Housing | Actions raised by fire risk assessments, and whether each was closed in time. | `gold_fact_fire_action` |
| Temporary Accommodation | Housing | Nightly charges against the dates and rate agreed. | `gold_placement_charge_check` |
| Care Provider Delivery | Care | Care hours delivered against hours invoiced. | `gold_care_invoice_check`, `gold_fact_care_package_monthly`, `gold_dim_provider` |
| Care at a Property | Care | One fact other services may use: someone at this property receives care. | `gold_care_flag` |
| Children's Services Timeliness | Care | Referrals decided and plans reviewed on time. | `gold_fact_child_referral`, `gold_child_plan_review_check` |
| School Admissions and Attendance | Education | School applications and attendance by school and month. | `gold_fact_school_application`, `gold_fact_attendance_monthly`, `gold_dim_school` |
| Education, Health and Care Plans | Education | Days taken to issue each plan against the 20 week limit. | `gold_fact_ehc_plan` |
| Parking Permits and Fines | Parking | Permits in force, fines paid, and fines issued to a vehicle that had a permit. | `gold_fact_parking_permit`, `gold_fact_penalty_charge` |
| Emergency Response | Emergency | Which homes to check first in an incident, and whether anyone was reached. | `gold_fact_emergency_incident`, `gold_emergency_priority_home` |
| Waste Collections | Environment | Households collected, bins missed and where each lorry went. | `gold_fact_collection`, `gold_fact_vehicle_day` |
| Service Spending | Finance | Spending and income by service, payments over 500 pounds and budgets. | `gold_fact_spend`, `gold_spend_over_500`, `gold_supplier_budget` |
| Supplier Assurance | Finance | Repeated invoices, payments above the approved amount and organisations with several roles. | `gold_order_reconciliation`, `gold_organisation_roles` |
| Statutory Returns | Finance | Monthly measures built from each service's own Gold, with small numbers withheld. | `gold_statutory_return` |
| Building Safety | Asset Management | Buildings, their parts and any certificate that is missing or out of date. | `gold_building_assets`, `gold_asset_assurance` |
| Information Requests | Corporate Services | Requests for information answered by their target date. | `gold_info_request_timeliness` |
| Highway Repairs | Infrastructure | Highway faults fixed by their target date. | `gold_road_watch_timeliness` |
| Planning Decisions | Planning | Planning applications decided by their target date. | `gold_planning_cases_timeliness` |
| Health Participation | Public Health | Programme take up by ward, with small groups withheld. | `gold_ward_participation` |
| Food Premises | Regulatory Services | Food businesses with follow up actions overdue. | `gold_premises_review` |
| Payroll Review | Workforce | Pay earned outside a period of employment. | `gold_pay_period_review` |
| Shared Calendar | Reference | One calendar that every domain joins to. | `gold_dim_date` |

## What you can learn

| Your focus | What to inspect |
| --- | --- |
| Billing | [`gold_property_billing_check`](contracts/revenues/council_tax/contracts/gold/gold_property_billing_check.yaml): homes with someone living there and no account, or two accounts |
| Golden record | [`gold_person_match`](contracts/residents/golden_record/contracts/gold/gold_person_match.yaml): every match scored out of 100. Near misses wait for a person |
| Repairs | [`gold_fact_repair_job`](contracts/housing/repairs/contracts/gold/gold_fact_repair_job.yaml): hours taken less hours paused, against the target, with the contractor's own report |
| Care | [`gold_care_invoice_check`](contracts/care/adult_social_care/contracts/gold/gold_care_invoice_check.yaml): hours delivered against hours invoiced, from two providers with different files |
| Fraud prevention | [`gold_fraud_check`](contracts/revenues/fraud_prevention/contracts/gold/gold_fraud_check.yaml): each claim is consistent or for review, with a reason an investigator can act on |
| Supplier payments | [`gold_order_reconciliation`](contracts/finance/procurement/contracts/gold/gold_order_reconciliation.yaml): repeated invoices and payments above the approved amount |
| Emergency response | [`gold_emergency_priority_home`](contracts/emergency/emergency_response/contracts/gold/gold_emergency_priority_home.yaml): which homes to visit first, using one care fact and no care details |
| Statutory reporting | [`gold_statutory_return`](contracts/finance/statutory_reporting/contracts/gold/gold_statutory_return.yaml): a children's figure that would show 1 to 4 cases is withheld |

## How AI agents work from it

Agents and engineers read and change the same files.

| What an agent needs | Where it is declared |
| --- | --- |
| What a field means | `description` on the field, in the contract |
| Who owns it | `ownership` in `_domain.yaml` |
| What is sensitive | `pii: true` on the field |
| How fresh and complete it should be | `slo` in `_domain.yaml` |
| What it depends on | `depends_on` in the system registry, `links` in the contract |
| Business concepts and how they relate | `concepts` and `relationships` in `_domain.yaml` |
| Agreed metrics | `metrics` in the contract |
| What went wrong | Quarantine rows and the run log |

A relationship, with the join columns written down:

```yaml
# contracts/places/_domain.yaml
relationships:
- from: Ward
  verb: contains
  to: Property
  cardinality: one_to_many
  x-columns:
    Ward: ward_code
    Property: ward_code
```

An agreed metric, defined once:

```yaml
# contracts/care/adult_social_care/contracts/gold/gold_fact_care_package_monthly.yaml
metrics:
- name: Care hours invoiced but not delivered
  aggregation: sum
  expr: hours_invoiced - hours_delivered
  filter: hours_invoiced > hours_delivered
  unit: hours
  date_column: month_start
  description: Hours invoiced beyond hours delivered, by package and month.
```

## Planted problems

The data generator plants these on purpose, so you can see each check catch something.

| Problem | Where it is caught |
| --- | --- |
| A home with someone living there and no council tax account | `gold_property_billing_check`: `missing_account` |
| Two accounts open on one property | `gold_property_billing_check`: `multiple_accounts` |
| A single person discount where the register shows two adults | `gold_single_person_discount_check`: `two_adults_on_register` |
| An emergency repair finished after its 24 hour target | `gold_fact_repair_job`: `completed_on_time = false` |
| A repair marked complete with no report from the contractor | `gold_fact_repair_job`: `has_contractor_completion = false` |
| A care provider invoicing for a package that had ended | `gold_care_invoice_check`: `package_ended` |
| A typed address that matches no property | `gold_address_match`: `no_matching_property` |
| A home humid for weeks with no damp case | `gold_damp_risk`: `high_humidity_no_case` |
| Care details typed into a housing contact record | Quarantined in `silver_contact_crm_contact` |
| A pupil recorded at 12 of 10 school sessions | Quarantined in `silver_pupil_records_attendance` |
| A school application from an address where the applicant does not live | `gold_fraud_check`: `not_registered_at_address` |
| A parking permit still in force for someone who moved out | `gold_fraud_check`: `not_registered_at_address` |
| A parking fine for having no permit, to a vehicle that had one | `gold_fact_penalty_charge`: `issued_despite_permit` |
| A child protection plan past its review date | `gold_child_plan_review_check`: `overdue` |
| One person with two contact centre records, one misspelt | `gold_golden_record`: `contact_records = 2` |
| A council tenant whose contact record gives another home address | `gold_fraud_check`: `gives_another_home_address` |
| A home with arranged care in a flood that nobody has reached | `gold_emergency_priority_home`: `visit_now` |

Some odd looking cases are valid and must pass: twins at one address are never merged, a full-time student does not end a
single person discount, and a repair paused at the tenant's request is still on time.

## Sample report

[`platform/reports/`](platform/reports/) holds a Power BI semantic model and a four-page report on the Gold tables. It covers
council tax, rent, repairs, damp, waste, contact and care. Education, parking, children's social care and emergencies are not in it yet.

| Page | What it answers |
| --- | --- |
| Services Overview | The main figure for each service |
| Homes & Wards | Repairs, damp and billing by ward |
| Exceptions | The planted problems as the Gold tables count them |
| Council Tax Reconciliation | What was billed against what was paid |

The model connects to Fabric SQL endpoints. To use Databricks, change its connection and queries. To change the report, edit
`make_report.py` and run it again.

## Run it

You need a Fabric capacity, a workspace you administer, `az login` as that workspace's admin, and `pip install pyyaml requests`.

```bash
cd platform/fabric
python deploy.py --workspace <workspace> --lakehouse <lakehouse> [--capacity <guid>]
```

Then run **`pl_data_00_mesh_orchestrator`** in the workspace. The first time, set `generate_estate_first` to true, which fills each system's landing folder with sample rows made from its Bronze contract. It is off by default, and without files there is nothing to load. The pipeline then runs every system in dependency order.

To deploy from GitHub instead, see [Deploy from GitHub](docs/deploy-from-github.md).

Running it uses paid compute. No live source credentials are needed.

### Realistic data

The orchestrator's seed makes plain sample rows. The council generator adds the planted problems and the expected figures:

```bash
cd scripts/council_data
python -m generators.generate --scale demo --out ../../data
python -m pytest tests -q
```

Scales are `demo` (1,200 properties), `integration` (ten times that) and `benchmark` (120,000 properties). The same seed
makes the same files. `data/manifest.json` lists each planted problem and the figures to expect. Copy each
`data/landing/<domain>/<system>/` folder into that domain's landing folder, then run the orchestrator with setup and seeding off.

### Check it without a platform

```bash
python platform/scripts/validate_release.py
```

## Verify a run

A finished job is not proof. Check accepted and rejected rows in each domain's `quarantine` tables, run status and quality results in the `lakelogic` tables, and freshness and row counts from the service level job.

## Limits

- This sector has not run from start to finish on Microsoft Fabric yet.
- The report's ward filter covers homes only. Council tax accounts and care packages carry no address.
- Someone who rents privately and is not registered to vote cannot be seen by the billing check.
- Every source arrives as files. Connections to a database, an API or SFTP are not shown.
- Council tax bands, charges and service targets are illustrative.
- Synthetic tests do not prove production performance, security or legal compliance.
- Separate lakehouses and declared owners do not create team permissions. Set those yourself.
- The retention and erasure jobs do not make you compliant with any law.
- Do not run reset pipelines against production tables.

## Documentation

| Read | For |
| --- | --- |
| [Business case](docs/business-case.md) | The problem, who owns what, the concepts and a story you can present |
| [Architecture reference](docs/architecture-reference.md) | Layout, run order, naming and adding a source system |
| [Data product walkthrough](docs/data-product-walkthrough.md) | One product from source to SQL |
| [Service catalogue](docs/service-catalogue.md) | Every system, what it sends and what it answers |
| [Blueprint design](docs/blueprint.md) | The design this repository was built from |

This repository is [Apache 2.0 licensed](LICENSE); retain the required notices when reusing it.
