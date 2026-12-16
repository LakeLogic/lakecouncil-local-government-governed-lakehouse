# LakeCouncil: local government blueprint

Status: built 2026-12-07 as this repository, extended 2026-12-12 with education, parking, children's social care, emergency response, the golden record, fraud prevention and statutory reporting (see the README for what is not covered). Part of the LakeLogic blueprint family.

LakeCouncil is a fictional English local council: council tax and benefits, housing (as a landlord),
adult and children's social care, education, electoral registration, parking, waste collection,
emergency response and resident contact. All data is synthetic. Planning is out of scope.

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
| Places | Address register | The Local Land and Property Gazetteer (LLPG): every property and its unique property reference number (UPRN) | Structured | Batch, full reload weekly |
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
| | Children's social care | Referrals, and plans with their review dates | Structured, plus case notes | Batch, daily |
| Education | School admissions | Schools, applications made by parents | Structured | Batch, daily |
| | Pupil records | School census, weekly attendance, education, health and care (EHC) plans | XML and CSV | Batch |
| Parking | Parking permits | Holder, address, vehicle, zone | Structured | Batch |
| | Penalty charges | Notices from handheld devices, payments | Semi-structured (JSON) and CSV | Batch, daily |
| Emergency | Emergency response | Incidents, homes affected, welfare checks | Semi-structured (JSON) and CSV | Batch, as it happens |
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
- Children's social care: `child_referral`, `child_plan`
- Education: `school`, `application`, `pupil`, `attendance`, `ehc_plan`
- Parking: `permit`, `penalty_charge`, `pcn_payment`
- Emergency: `incident`, `affected_property`, `welfare_check`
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
| `fact_attendance_monthly` | One school per month | Attendance rate |
| `fact_ehc_plan` | One EHC plan request | Issued within 20 weeks |
| `fact_child_referral` | One children's social care referral | Decided within one working day |
| `fact_penalty_charge` | One penalty charge notice | Paid; issued despite a valid permit |
| `fact_emergency_incident` | One incident | Homes affected and evacuated |

Cross-domain products: One view of a resident across services; Property billing check
(occupied but not billed, billed but empty); Damp risk (sensors, repairs and inspections
together); Care provider invoice check; Golden record (person matching across the contact centre, electoral registration,
council tax, parking and school admissions); Fraud check; Emergency priority homes; Statutory return.

Agreed metrics: council tax collection rate, rent collection rate, repairs completed on time,
homes with open damp cases, missed bins per 100,000 collections, first-contact resolution,
complaints answered on time, care hours invoiced but not delivered, school attendance, EHC plans issued
within 20 weeks, children's referrals decided within one working day, penalty charges paid, duplicate
resident records merged, claims for fraud review, priority homes not reached in an emergency.

## 5. Governance

Retention periods and privacy rules below are LakeCouncil's fictional demonstration policy, not
legal guidance. A classification tag only says what the data is; masking, restricted access and
erasure are separate steps, each with evidence that it ran.

- Personal data: residents' names, addresses, finances, benefit evidence, care needs and health
  (special category), and children in households.
- Care records are restricted to care staff; other services see only that a person has a care
  flag, when allowed.
- Children are held by reference only and never named; children's social care is restricted to children's services.
- Emergency response learns one care fact: that a property receives care.
- A possible match or a fraud flag is a prompt for a person, never a decision.
- Published figures about children are withheld when they would show 1 to 4 cases.
- The electoral register may be used only for permitted purposes.
- Retention: council tax 6 years; tenancy records 6 years after the tenancy ends; care records 8
  years after care ends; children's social care 25 years after the case closes; pupil records 7 years after
  leaving; parking permits 2 years after they end.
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
- A pupil recorded at more sessions than the school was open.
- A school application from an address where the applicant does not live.
- A parking permit still in force for someone who moved out.
- A penalty charge for having no permit, to a vehicle that had one.
- A child protection plan past its review date.
- One person with two contact centre records, the second misspelt.
- A council tenant whose contact record gives another home address.
- A home with arranged care in a flood that nobody has reached.

Must pass: two adults where one is a full-time student (discount still valid); a repair paused
for a tenant-requested appointment; twins at one address (never merged).

## 7. Size

Three scales, one generator, one seed:
- **Demo:** about 1% of benchmark. Runs in minutes on a laptop; every planted problem can be counted by hand.
- **Integration:** about 10%. Several files per source, a restart mid-run, late and resent files.
- **Benchmark:** the volumes below, with compute and timings recorded alongside the results.

76 Bronze tables, 76 Silver, 53 Gold, 18 domains including Reference. Benchmark: 120,000 properties, 200,000
residents, 15,000 tenancies, 60,000 repairs, 5M sensor readings.

## Open questions

1. English council rules (council tax bands, housing landlord) or a generic public body?
2. Keep adult social care? It is the strongest privacy story and the most sensitive data.
