# LakeCouncil: public sector blueprint

Status: built 2026-12-07 as this repository (see the README for what is not covered). Part of the LakeLogic blueprint family.

LakeCouncil is a fictional English local council: council tax, housing (as a landlord), adult
social care referrals, waste collection and resident contact. All data is synthetic. Schools and
planning are out of scope.

## Business question

Do residents get the right service and the right bill, when the same person appears differently
in every council system?

If it goes unanswered: vulnerable residents missed between services, wrong council tax bills,
and repairs that breach their deadlines.

## Minimum working slice

Council tax accounts, housing tenancies and the address register: one matched resident and
property view, with a check that every occupied property is billed exactly once.

## 1. Domains and source systems

| Domain | Source system | What it holds | Shape | Arrives |
|---|---|---|---|---|
| Residents | Contact centre CRM | Residents, contacts, requests, complaints | Structured, plus transcripts | Batch, daily |
| | Online forms | Reports and applications from the website (missed bins, potholes) | Semi-structured (JSON) | Stream |
| | Electoral register | Registered electors by address | CSV | Batch, monthly |
| Places | Address register | Every property and its unique property reference number | Structured | Batch, full reload weekly |
| | Street works | Roadworks and permits | Semi-structured (XML) | Batch |
| Revenues | Council tax | Accounts, liable people, bands, discounts, bills, payments | Structured | Batch, incremental |
| | Valuation list | Property bands from the national valuation office | Fixed-width file | Batch, monthly |
| | Benefits | Council tax support claims and awards | Structured, plus evidence documents | Batch |
| | Payments | Bank and card payments | CSV | Batch, daily |
| Housing | Housing management | Tenancies, rent, arrears | Structured | Batch, incremental |
| | Repairs | Repair jobs, priorities, deadlines, contractors | Structured | Batch, updated during the day |
| | Contractor updates | Job progress and completion from each contractor | CSV and JSON, each contractor's layout | Batch, late |
| | Damp and mould reports | Inspection reports and photos | Documents (PDF, images) | Batch |
| | Building sensors | Humidity and temperature in council homes | Semi-structured (JSON) | Stream |
| Care | Adult social care | Referrals, assessments, care packages | Structured, plus case notes | Batch |
| | Care providers | Care hours delivered and invoiced | CSV, each provider's layout | Batch, monthly |
| Environment | Waste collection | Rounds, collections, missed bins | Structured | Batch |
| | Vehicle trackers | Bin lorry GPS | Semi-structured (JSON) | Stream |
| Finance | General ledger | Spending and income by service | Structured | Batch |
| | Open data (outbound) | Spending over £500 published monthly | CSV out | Batch, outbound |

## 2. What each source tests

| Pattern | Where it shows up |
|---|---|
| Full reload | Address register |
| Incremental by date | Bills, payments, repairs |
| Change history | A property's band changes; a person moves in and out |
| Matching without a shared key | One resident across council tax, housing, care and the electoral register |
| Matching on reference data | Every record tied to a property reference; free-text addresses matched to it |
| Many layouts, one meaning | Each contractor and care provider |
| Deadlines | Repairs judged against priority-based target times |
| Late data | Contractor completions reported days later |
| Document extraction | Benefit evidence, inspection findings |
| Status changes (kept, never deleted) | A tenancy ends; a council tax account closes |
| Source deletions | A duplicate online report withdrawn |
| Privacy actions | Care records restricted to care staff; a resident's contact history erased after the retention period |

## 3. Silver tables

- Residents: `resident`, `resident_match`, `contact`, `request`, `complaint`, `elector`
- Places: `property`, `street`, `street_work`
- Revenues: `ct_account`, `ct_liable_person`, `ct_band`, `ct_discount`, `ct_bill`, `ct_payment`, `support_claim`
- Housing: `tenancy`, `rent_charge`, `rent_payment`, `repair_job`, `repair_update`, `inspection`, `home_sensor_reading`
- Care: `care_referral`, `assessment`, `care_package`, `care_delivered`
- Environment: `round`, `collection`, `missed_bin`, `vehicle_position`
- Finance: `journal_entry`, `supplier_payment`

## 4. Gold

Dimensions: resident (matched, with history), property, ward, service, contractor, provider,
date.

| Fact | One row is | Example use |
|---|---|---|
| `fact_ct_account_monthly` | One account per month | Collection rate, arrears |
| `fact_repair_job` | One repair | Completed on time, by priority |
| `fact_rent_monthly` | One tenancy per month | Rent arrears |
| `fact_request` | One resident request | Volumes, response time |
| `fact_care_package_monthly` | One package per month | Cost, hours delivered against invoiced |
| `fact_collection` | One round per day | Missed bins |
| `fact_home_conditions_daily` | One home per day | Homes at damp risk |

Cross-domain products: One view of a resident across services; Property billing check
(occupied but not billed, billed but empty); Damp risk (sensors, repairs and inspections
together); Care provider invoice check.

Agreed metrics: council tax collection rate, rent collection rate, repairs completed on time,
homes with open damp cases, missed bins per 100,000 collections, first-contact resolution,
complaints answered on time, care hours invoiced but not delivered.

## 5. Governance

Retention periods and privacy rules below are LakeCouncil's fictional demonstration policy, not
legal guidance. A classification tag only says what the data is; masking, restricted access and
erasure are separate steps, each with evidence that it ran.

- Personal data: residents' names, addresses, finances, benefit evidence, care needs and health
  (special category), and children in households.
- Care records are restricted to care staff; other services see only that a person has a care
  flag, when allowed.
- The electoral register may be used only for permitted purposes.
- Retention: council tax 6 years; tenancy records 6 years after the tenancy ends; care records 8
  years after care ends.
- Reconciliation: every occupied property has one council tax account; bills equal band charge
  less discounts; care invoiced equals care delivered.

## 6. Planted problems

- An occupied property with no council tax account.
- Two council tax accounts on one property for the same dates.
- A single-person discount where the electoral register shows two adults.
- An emergency repair completed after its 24-hour target.
- A repair marked complete with no completion update from the contractor.
- A care provider invoicing hours for a package that had ended.
- A free-text address that matches no property.
- A home with humidity above 70% for two weeks and no damp case.
- A resident's care notes visible in the housing contact record.

Must pass: two adults where one is a full-time student (discount still valid); a repair paused
for a tenant-requested appointment.

## 7. Size

Three scales, one generator, one seed:
- **Demo:** about 1% of benchmark. Runs in minutes on a laptop; every planted problem can be counted by hand.
- **Integration:** about 10%. Several files per source, a restart mid-run, late and resent files.
- **Benchmark:** the volumes below, with compute and timings recorded alongside the results.

About 26 source tables, 38 Silver, 15 Gold, 7 domains. Benchmark: 120,000 properties, 200,000
residents, 15,000 tenancies, 60,000 repairs, 5M sensor readings.

## Open questions

1. English council rules (council tax bands, housing landlord) or a generic public body?
2. Keep adult social care? It is the strongest privacy story and the most sensitive data.
