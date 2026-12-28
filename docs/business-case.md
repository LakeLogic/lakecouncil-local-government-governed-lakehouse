# LakeCouncil: the business case

[Back to the README](../README.md)

LakeCouncil is a fictional English council. It shows how services that share no common system can still describe, check and join their data. Every number is synthetic.

## The problem

A council runs dozens of services, each with its own system and its own name for the same person or place.

- **Revenues** bills the accounts it has. It cannot see a home where someone lives and nobody is billed.
- **Housing** marks a repair complete. The contractor's own file may say nothing, or say something else.
- **Care** pays invoices by the hour. Two providers report hours in two layouts, and one may bill after the care ended.
- **Contact centre** staff may hold two records for one resident, with two spellings.
- **AI agents inherit all of this.** Ask one how many homes are unbilled and it can only answer from what is written down.

## Who owns what

| Domain | Accountable owner | Systems |
| --- | --- | --- |
| Residents | Director of Customer Services | contact crm, electoral register, golden record, household register, online forms |
| Places | Head of Property Information | address register, street works |
| Revenues | Head of Revenues and Benefits | benefits, business rates, council tax, fraud prevention, payments, valuation list |
| Housing | Director of Housing | building sensors, contractor updates, damp reports, fire safety, housing management, housing options, repairs, stock condition |
| Care | Director of Adult Social Care | adult social care, care providers, childrens social care |
| Education | Director of Children and Education | pupil records, school admissions |
| Parking | Head of Parking Services | parking permits, penalty charges |
| Emergency | Head of Emergency Planning | emergency response |
| Environment | Head of Waste Services | vehicle trackers, waste collection |
| Finance | Director of Finance | general ledger, open data, procurement, statutory reporting |
| Asset Management | Director of Asset Management | asset track |
| Corporate Services | Director of Corporate Services | info request |
| Infrastructure | Director of Infrastructure | road watch |
| Planning | Director of Planning | planning cases |
| Public Health | Director of Public Health | health insight |
| Regulatory Services | Director of Regulatory Services | civic licence |
| Workforce | Director of Workforce | people hub |
| Reference | Head of Data | internal |

Ownership is declared in each domain's `_domain.yaml`.

## Business ontology

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/lakecouncil_ontology_dark.svg">
  <img alt="LakeCouncil business ontology: 12 concepts; Tenancy, Property, Resident, Council tax account and Repair job have the most links" src="images/lakecouncil_ontology_light.svg" width="760">
</picture>

*Circle size is how many Silver contracts carry the concept's identifier. A shared column name is a hint, not proof of a valid join; the relationships below say how each one joins.*

### Concepts

| Concept | Meaning | Identifier | Owner | Contract |
| --- | --- | --- | --- | --- |
| Resident | A person known to the contact centre. | `resident_id` | Residents | [`silver_contact_crm_resident`](../contracts/residents/contact_crm/contracts/silver/silver_contact_crm_resident.yaml) |
| Elector | A person registered to vote at an address. | `elector_id` | Residents | [`silver_electoral_register_elector`](../contracts/residents/electoral_register/contracts/silver/silver_electoral_register_elector.yaml) |
| Service request | Something a resident asked the council to do. | `request_id` | Residents | [`silver_contact_crm_request`](../contracts/residents/contact_crm/contracts/silver/silver_contact_crm_request.yaml) |
| Complaint | A formal complaint, with the date a reply is due. | `complaint_id` | Residents | [`silver_contact_crm_complaint`](../contracts/residents/contact_crm/contracts/silver/silver_contact_crm_complaint.yaml) |
| Household member | A person declared as part of a household at a property for a period. | `member_id` | Residents | [`silver_household_register_membership`](../contracts/residents/household_register/contracts/silver/silver_household_register_membership.yaml) |
| Resident contact | One call, email or visit a resident makes to the contact centre, with the agent's note. | `contact_id` | Residents | [`silver_contact_crm_contact`](../contracts/residents/contact_crm/contracts/silver/silver_contact_crm_contact.yaml) |
| Online form | A report or application sent through the council website. A withdrawn one is marked. | `submission_id` | Residents | [`silver_online_forms_form_submission`](../contracts/residents/online_forms/contracts/silver/silver_online_forms_form_submission.yaml) |
| Property | A building or home on the national address list. | `uprn` | Places | [`silver_address_register_property`](../contracts/places/address_register/contracts/silver/silver_address_register_property.yaml) |
| Ward | An area of the borough that elects councillors. | `ward_code` | Places | [`silver_address_register_ward`](../contracts/places/address_register/contracts/silver/silver_address_register_ward.yaml) |
| Street | A named street in the borough. | `street_code` | Places | [`silver_address_register_street`](../contracts/places/address_register/contracts/silver/silver_address_register_street.yaml) |
| Street works | A permit to dig up or close part of a street. | `permit_id` | Places | [`silver_street_works_street_work`](../contracts/places/street_works/contracts/silver/silver_street_works_street_work.yaml) |
| Council tax account | The bill payer's account for one property. | `account_ref` | Revenues | [`silver_council_tax_ct_account`](../contracts/revenues/council_tax/contracts/silver/silver_council_tax_ct_account.yaml) |
| Council tax instalment | One month's charge on an account, after discounts and support. | `bill_id` | Revenues | [`silver_council_tax_ct_bill`](../contracts/revenues/council_tax/contracts/silver/silver_council_tax_ct_bill.yaml) |
| Council tax payment | Money received against an account. | `payment_id` | Revenues | [`silver_payments_ct_payment`](../contracts/revenues/payments/contracts/silver/silver_payments_ct_payment.yaml) |
| Council tax discount | A reduction on an account, such as for one adult living alone. | `discount_id` | Revenues | [`silver_council_tax_ct_discount`](../contracts/revenues/council_tax/contracts/silver/silver_council_tax_ct_discount.yaml) |
| Council tax band | The valuation band of a home from a given date. | `band` | Revenues | [`silver_valuation_list_valuation_band`](../contracts/revenues/valuation_list/contracts/silver/silver_valuation_list_valuation_band.yaml) |
| Support claim | A request for help with council tax, and the decision. | `claim_id` | Revenues | [`silver_benefits_support_claim`](../contracts/revenues/benefits/contracts/silver/silver_benefits_support_claim.yaml) |
| Business rates account | A period when an operator owes rates for a property. | `rate_account_id` | Revenues | [`silver_business_rates_rate_account`](../contracts/revenues/business_rates/contracts/silver/silver_business_rates_rate_account.yaml) |
| Council tax disregard | An adult not counted for council tax, such as a full-time student or carer, with the evidence seen. | `disregard_id` | Revenues | [`silver_council_tax_ct_disregard`](../contracts/revenues/council_tax/contracts/silver/silver_council_tax_ct_disregard.yaml) |
| Liable person | A named person who must pay the council tax on an account, with the dates it applies. | No single column | Revenues | [`silver_council_tax_ct_liable_person`](../contracts/revenues/council_tax/contracts/silver/silver_council_tax_ct_liable_person.yaml) |
| Tenancy | An agreement to rent a council home. | `tenancy_ref` | Housing | [`silver_housing_management_tenancy`](../contracts/housing/housing_management/contracts/silver/silver_housing_management_tenancy.yaml) |
| Rent charge | One week's rent due on a tenancy. | `charge_id` | Housing | [`silver_housing_management_rent_charge`](../contracts/housing/housing_management/contracts/silver/silver_housing_management_rent_charge.yaml) |
| Rent payment | Money received against a tenancy. | `payment_id` | Housing | [`silver_housing_management_rent_payment`](../contracts/housing/housing_management/contracts/silver/silver_housing_management_rent_payment.yaml) |
| Repair job | A repair to a council home, with its priority and target. | `job_ref` | Housing | [`silver_repairs_repair_job`](../contracts/housing/repairs/contracts/silver/silver_repairs_repair_job.yaml) |
| Repair contractor | A company that carries out repairs for the council. | `contractor_code` | Housing | [`silver_repairs_contractor`](../contracts/housing/repairs/contracts/silver/silver_repairs_contractor.yaml) |
| Work order detail | The delivery route and latest known visit and safety milestones for a repair. | `job_ref` | Housing | [`silver_repairs_work_order_detail`](../contracts/housing/repairs/contracts/silver/silver_repairs_work_order_detail.yaml) |
| Rent adjustment | A signed ledger entry for a tenancy including opening balances. | `entry_id` | Housing | [`silver_housing_management_rent_adjustment`](../contracts/housing/housing_management/contracts/silver/silver_housing_management_rent_adjustment.yaml) |
| Service standard | A versioned target and deadline milestone for a repair priority. | `standard_id` | Housing | [`silver_repairs_service_standard`](../contracts/housing/repairs/contracts/silver/silver_repairs_service_standard.yaml) |
| Damp inspection | A visit to check a home for damp, with how bad it was. | `inspection_ref` | Housing | [`silver_damp_reports_inspection`](../contracts/housing/damp_reports/contracts/silver/silver_damp_reports_inspection.yaml) |
| Home sensor reading | A reading of humidity and temperature in a council home. | `reading_id` | Housing | [`silver_building_sensors_sensor_reading`](../contracts/housing/building_sensors/contracts/silver/silver_building_sensors_sensor_reading.yaml) |
| Stock condition survey | A surveyor's visit to a council home, with its Decent Homes result. | `survey_ref` | Housing | [`silver_stock_condition_condition_survey`](../contracts/housing/stock_condition/contracts/silver/silver_stock_condition_condition_survey.yaml) |
| Proven decent homes | Council homes whose latest accepted survey passed the Decent Homes Standard. A home with no result is not proven. | `decent_homes` | Housing | [`gold_fact_home_condition`](../contracts/housing/stock_condition/contracts/gold/gold_fact_home_condition.yaml) |
| Temporary accommodation placement | A household's stay in temporary accommodation. | `placement_id` | Housing | [`silver_housing_options_placement`](../contracts/housing/housing_options/contracts/silver/silver_housing_options_placement.yaml) |
| Nightly accommodation charge | One invoiced night of a placement. | `charge_id` | Housing | [`silver_housing_options_night_charge`](../contracts/housing/housing_options/contracts/silver/silver_housing_options_night_charge.yaml) |
| Household | A group of people who live together, or who are placed in temporary accommodation together. | `household_id` | Housing | [`silver_household_register_membership`](../contracts/residents/household_register/contracts/silver/silver_household_register_membership.yaml) |
| Contractor update | A message from a repair contractor about what happened on a repair job, often sent days late. | `update_id` | Housing | [`silver_contractor_updates_ashby_update`](../contracts/housing/contractor_updates/contracts/silver/silver_contractor_updates_ashby_update.yaml) |
| Care referral | A request for the council to look at an adult's care needs. | `referral_id` | Care | [`silver_adult_social_care_care_referral`](../contracts/care/adult_social_care/contracts/silver/silver_adult_social_care_care_referral.yaml) |
| Care assessment | A decision on whether a person is eligible for care. | `assessment_id` | Care | [`silver_adult_social_care_assessment`](../contracts/care/adult_social_care/contracts/silver/silver_adult_social_care_assessment.yaml) |
| Care package | Weekly care hours agreed for one person with one provider. | `package_ref` | Care | [`silver_adult_social_care_care_package`](../contracts/care/adult_social_care/contracts/silver/silver_adult_social_care_care_package.yaml) |
| Care visit | One visit by a care provider, with the hours delivered and invoiced. | `visit_id` | Care | [`silver_care_providers_carewell_visit`](../contracts/care/care_providers/contracts/silver/silver_care_providers_carewell_visit.yaml) |
| Child referral | A concern about a child, and whether it was decided in time. | `referral_id` | Care | [`silver_childrens_social_care_child_referral`](../contracts/care/childrens_social_care/contracts/silver/silver_childrens_social_care_child_referral.yaml) |
| Child plan | A plan to support or protect a child, with its review date. | `plan_ref` | Care | [`silver_childrens_social_care_child_plan`](../contracts/care/childrens_social_care/contracts/silver/silver_childrens_social_care_child_plan.yaml) |
| Care provider | A company that delivers care at home. | `provider_code` | Care | [`gold_dim_provider`](../contracts/care/adult_social_care/contracts/gold/gold_dim_provider.yaml) |
| Child | A child known to the council's children's social care service. | `child_id` | Care | [`silver_childrens_social_care_child_referral`](../contracts/care/childrens_social_care/contracts/silver/silver_childrens_social_care_child_referral.yaml) |
| School | A school in the borough. | `school_code` | Education | [`silver_school_admissions_school`](../contracts/education/school_admissions/contracts/silver/silver_school_admissions_school.yaml) |
| Pupil | A child on the school census. | `pupil_ref` | Education | [`silver_pupil_records_pupil`](../contracts/education/pupil_records/contracts/silver/silver_pupil_records_pupil.yaml) |
| School application | A request for a school place. | `application_id` | Education | [`silver_school_admissions_application`](../contracts/education/school_admissions/contracts/silver/silver_school_admissions_application.yaml) |
| Attendance return | One pupil's sessions possible and attended in a week. | `attendance_id` | Education | [`silver_pupil_records_attendance`](../contracts/education/pupil_records/contracts/silver/silver_pupil_records_attendance.yaml) |
| EHC plan | An education, health and care plan request, and when it was issued. | `plan_ref` | Education | [`silver_pupil_records_ehc_plan`](../contracts/education/pupil_records/contracts/silver/silver_pupil_records_ehc_plan.yaml) |
| Parking permit | Permission to park a vehicle in a zone. | `permit_id` | Parking | [`silver_parking_permits_permit`](../contracts/parking/parking_permits/contracts/silver/silver_parking_permits_permit.yaml) |
| Penalty charge | A parking fine issued to a vehicle. | `pcn_ref` | Parking | [`silver_penalty_charges_penalty_charge`](../contracts/parking/penalty_charges/contracts/silver/silver_penalty_charges_penalty_charge.yaml) |
| Penalty charge payment | Money received against a parking fine. | `payment_id` | Parking | [`silver_penalty_charges_pcn_payment`](../contracts/parking/penalty_charges/contracts/silver/silver_penalty_charges_pcn_payment.yaml) |
| Emergency incident | A flood, power cut or similar event the council responds to. | `incident_id` | Emergency | [`silver_emergency_response_incident`](../contracts/emergency/emergency_response/contracts/silver/silver_emergency_response_incident.yaml) |
| Affected home | A home inside an incident's area. | `affected_id` | Emergency | [`silver_emergency_response_affected_property`](../contracts/emergency/emergency_response/contracts/silver/silver_emergency_response_affected_property.yaml) |
| Welfare check | A check on a home during an incident. | `check_id` | Emergency | [`silver_emergency_response_welfare_check`](../contracts/emergency/emergency_response/contracts/silver/silver_emergency_response_welfare_check.yaml) |
| Bin round | A route a lorry collects on one day of the week. | `round_code` | Environment | [`silver_waste_collection_round`](../contracts/environment/waste_collection/contracts/silver/silver_waste_collection_round.yaml) |
| Bin collection | One round on one day. | `collection_id` | Environment | [`silver_waste_collection_collection`](../contracts/environment/waste_collection/contracts/silver/silver_waste_collection_collection.yaml) |
| Missed bin | A bin reported as not collected. | `missed_id` | Environment | [`silver_waste_collection_missed_bin`](../contracts/environment/waste_collection/contracts/silver/silver_waste_collection_missed_bin.yaml) |
| Bin lorry | A lorry the council uses to collect bins. | `vehicle_id` | Environment | [`silver_waste_collection_round`](../contracts/environment/waste_collection/contracts/silver/silver_waste_collection_round.yaml) |
| Lorry position | Where a bin lorry was at one moment, and how fast it was going. | `position_id` | Environment | [`silver_vehicle_trackers_vehicle_position`](../contracts/environment/vehicle_trackers/contracts/silver/silver_vehicle_trackers_vehicle_position.yaml) |
| Supplier | An organisation that supplies the council. | `supplier_id` | Finance | [`silver_procurement_supplier`](../contracts/finance/procurement/contracts/silver/silver_procurement_supplier.yaml) |
| Purchase order | Spending approved before it is made. | `order_id` | Finance | [`silver_procurement_purchase_order`](../contracts/finance/procurement/contracts/silver/silver_procurement_purchase_order.yaml) |
| Invoice | A supplier's bill. The same one may be sent twice. | `invoice_id` | Finance | [`silver_procurement_invoice`](../contracts/finance/procurement/contracts/silver/silver_procurement_invoice.yaml) |
| Supplier payment | Money paid to a supplier. | `payment_id` | Finance | [`silver_general_ledger_supplier_payment`](../contracts/finance/general_ledger/contracts/silver/silver_general_ledger_supplier_payment.yaml) |
| Building | A block or standalone facility the council maintains. | `building_id` | Asset Management | [`silver_asset_track_building`](../contracts/asset_management/asset_track/contracts/silver/silver_asset_track_building.yaml) |
| Building unit | One address within a building. | `unit_id` | Asset Management | [`silver_asset_track_building_unit`](../contracts/asset_management/asset_track/contracts/silver/silver_asset_track_building_unit.yaml) |
| Building component | A maintained part of a building, such as a lift. | `asset_id` | Asset Management | [`silver_asset_track_asset`](../contracts/asset_management/asset_track/contracts/silver/silver_asset_track_asset.yaml) |
| Component inspection | A safety check on a component, with the date its certificate ends. | `inspection_id` | Asset Management | [`silver_asset_track_inspection`](../contracts/asset_management/asset_track/contracts/silver/silver_asset_track_inspection.yaml) |
| Highway defect | A fault on a street, such as a pothole. | `defect_id` | Infrastructure | [`silver_road_watch_defect`](../contracts/infrastructure/road_watch/contracts/silver/silver_road_watch_defect.yaml) |
| Planning application | A request for permission to build or change a property. | `application_id` | Planning | [`silver_planning_cases_application`](../contracts/planning/planning_cases/contracts/silver/silver_planning_cases_application.yaml) |
| Ward participation | How many people in a ward joined a health programme, with no names. | `observation_id` | Public Health | [`silver_health_insight_ward_indicator`](../contracts/public_health/health_insight/contracts/silver/silver_health_insight_ward_indicator.yaml) |
| Food premises | A registered food business at a property. | `premises_id` | Regulatory Services | [`silver_civic_licence_premises`](../contracts/regulatory_services/civic_licence/contracts/silver/silver_civic_licence_premises.yaml) |
| Food inspection | A hygiene visit to a food business. | `inspection_id` | Regulatory Services | [`silver_civic_licence_inspection`](../contracts/regulatory_services/civic_licence/contracts/silver/silver_civic_licence_inspection.yaml) |
| Business operator | The person or company that runs a food business or occupies a property for business. | `operator_id` | Regulatory Services | [`silver_civic_licence_premises`](../contracts/regulatory_services/civic_licence/contracts/silver/silver_civic_licence_premises.yaml) |
| Employment | One period a person worked for the council. | `employment_id` | Workforce | [`silver_people_hub_employment`](../contracts/workforce/people_hub/contracts/silver/silver_people_hub_employment.yaml) |
| Pay line | One line of regular pay and the date it was earned. | `line_id` | Workforce | [`silver_people_hub_pay_line`](../contracts/workforce/people_hub/contracts/silver/silver_people_hub_pay_line.yaml) |

### Relationships

| Relationship | Joins on | How many |
| --- | --- | --- |
| Ward contains Property | `ward_code` | one to many |
| Ward contains Street | `ward_code` | one to many |
| Street runs past Property | `street_code` | one to many |
| Street is closed by Street works | `street_code` | one to many |
| Property is home to Resident | `uprn` | one to many |
| Property registers Elector | `uprn` | one to many |
| Resident makes Service request | `resident_id` | one to many |
| Resident makes Complaint | `resident_id` | one to many |
| Resident is declared as Household member | `resident_id` | one to many |
| Property is charged through Council tax account | `uprn` | one to many |
| Property is valued in Council tax band | `uprn` | one to many |
| Council tax account is billed by Council tax instalment | `account_ref` | one to many |
| Council tax account is paid by Council tax payment | `account_ref` | one to many |
| Council tax account is reduced by Council tax discount | `account_ref` | one to many |
| Council tax account is helped by Support claim | `account_ref` | one to many |
| Property is rated in Business rates account | `uprn` | one to many |
| Property is let under Tenancy | `uprn` | one to many |
| Resident holds Tenancy | `resident_id` | one to many |
| Tenancy is charged by Rent charge | `tenancy_ref` | one to many |
| Tenancy is paid by Rent payment | `tenancy_ref` | one to many |
| Property needs Repair job | `uprn` | one to many |
| Repair contractor carries out Repair job | `contractor_code` | one to many |
| Repair job has current details in Work order detail | `job_ref` | one to one |
| Tenancy has adjustments in Rent adjustment | `tenancy_ref` | one to many |
| Service standard sets the deadline for Repair job | `priority` | one to many |
| Property is checked by Damp inspection | `uprn` | one to many |
| Property sends Home sensor reading | `uprn` | one to many |
| Tenancy is inspected in Stock condition survey | `uprn` | many to many |
| Tenancy is counted in Proven decent homes | not recorded | many to one |
| Stock condition survey gives the evidence for Proven decent homes | not recorded | many to one |
| Temporary accommodation placement is invoiced by Nightly accommodation charge | `placement_id` | one to many |
| Supplier provides Temporary accommodation placement | `supplier_id` | one to many |
| Resident is the subject of Care referral | `resident_id` | one to many |
| Care referral leads to Care assessment | `referral_id` | one to many |
| Care provider is paid for Care package | `provider_code` | one to many |
| Care package is delivered by Care visit | `package_ref` | one to many |
| Property is named in Child referral | `uprn` | one to many |
| Child referral can lead to Child plan | `child_id` | unknown |
| Ward contains School | `ward_code` | one to many |
| Property is the site of School | `uprn` | one to one |
| Property is home to Pupil | `uprn` | one to many |
| School teaches Pupil | `school_code` | one to many |
| School is asked for in School application | `school_code` | one to many |
| Pupil is counted in Attendance return | `pupil_ref` | one to many |
| Pupil can have EHC plan | `pupil_ref` | one to many |
| Property is given for Parking permit | `uprn` | one to many |
| Street is where Penalty charge | `street_code` | one to many |
| Penalty charge is paid by Penalty charge payment | `pcn_ref` | one to many |
| Ward has Emergency incident | `ward_code` | one to many |
| Emergency incident affects Affected home | `incident_id` | one to many |
| Property becomes Affected home | `uprn` | one to many |
| Emergency incident prompts Welfare check | `incident_id` | one to many |
| Ward is served by Bin round | `ward_code` | one to many |
| Bin round runs as Bin collection | `round_code` | one to many |
| Bin round is reported in Missed bin | `round_code` | one to many |
| Supplier is sent Purchase order | `supplier_id` | one to many |
| Purchase order is billed by Invoice | `order_id` | one to many |
| Purchase order is paid by Supplier payment | `order_id` = `purchase_order` | one to many |
| Building contains Building unit | `building_id` | one to many |
| Property is Building unit | `uprn` | one to many |
| Building relies on Building component | `building_id` | one to many |
| Building component is certified by Component inspection | `asset_id` | one to many |
| Property is the site of Planning application | `uprn` | one to many |
| Street has Highway defect | `street_code` | one to many |
| Property is the site of Food premises | `uprn` | one to many |
| Food premises is checked by Food inspection | `premises_id` | one to many |
| Ward is measured by Ward participation | `ward_code` | one to many |
| Employment is paid by Pay line | `employment_id` | one to many |
| Child is raised in Child referral | `child_id` | one to many |
| Child is supported by Child plan | `child_id` | one to many |
| Bin lorry drives Bin round | `vehicle_id` | one to many |
| Bin lorry reports Lorry position | `vehicle_id` | one to many |
| Household is made up of Household member | `household_id` | one to many |
| Household stays in Temporary accommodation placement | `household_id` | one to many |
| Repair job is updated by Contractor update | `job_ref` | one to many |
| Business operator runs Food premises | `operator_id` | one to many |
| Business operator owes rates on Business rates account | `operator_id` | one to many |
| Resident gets in touch through Resident contact | `resident_id` | one to many |
| Property is named in Online form | `uprn` | one to many |
| Council tax account is adjusted for Council tax disregard | `account_ref` | one to many |
| Elector is granted Council tax disregard | `elector_id` | one to many |
| Liable person must pay Council tax account | `account_ref` | many to one |
| Resident makes Support claim | `resident_id` | one to many |

### Agreed metrics

| Metric | Meaning | Defined in |
| --- | --- | --- |
| Care hours invoiced but not delivered | Hours invoiced beyond hours delivered, by package and month. | [`gold_fact_care_package_monthly`](../contracts/care/adult_social_care/contracts/gold/gold_fact_care_package_monthly.yaml) |
| Care cost | Invoiced care, pounds. | [`gold_fact_care_package_monthly`](../contracts/care/adult_social_care/contracts/gold/gold_fact_care_package_monthly.yaml) |
| Child plan reviews overdue | Plans past their review date with no review. | [`gold_child_plan_review_check`](../contracts/care/childrens_social_care/contracts/gold/gold_child_plan_review_check.yaml) |
| Children's referrals decided | Referrals with a decision. | [`gold_fact_child_referral`](../contracts/care/childrens_social_care/contracts/gold/gold_fact_child_referral.yaml) |
| Children's referrals decided within one working day | Decided by the end of the next working day. | [`gold_fact_child_referral`](../contracts/care/childrens_social_care/contracts/gold/gold_fact_child_referral.yaml) |
| Children's referrals decided within one working day rate | Referrals decided within one working day, divided by referrals decided. | [`gold_fact_child_referral`](../contracts/care/childrens_social_care/contracts/gold/gold_fact_child_referral.yaml) |
| School sessions attended | Sessions attended. | [`gold_fact_attendance_monthly`](../contracts/education/pupil_records/contracts/gold/gold_fact_attendance_monthly.yaml) |
| School sessions possible | Sessions possible. | [`gold_fact_attendance_monthly`](../contracts/education/pupil_records/contracts/gold/gold_fact_attendance_monthly.yaml) |
| School attendance rate | Sessions attended, divided by sessions possible. | [`gold_fact_attendance_monthly`](../contracts/education/pupil_records/contracts/gold/gold_fact_attendance_monthly.yaml) |
| EHC plans issued | Final plans issued. | [`gold_fact_ehc_plan`](../contracts/education/pupil_records/contracts/gold/gold_fact_ehc_plan.yaml) |
| EHC plans issued within 20 weeks | Final plans issued within 20 weeks of the request. | [`gold_fact_ehc_plan`](../contracts/education/pupil_records/contracts/gold/gold_fact_ehc_plan.yaml) |
| EHC plans issued within 20 weeks rate | Plans issued within 20 weeks, divided by plans issued. | [`gold_fact_ehc_plan`](../contracts/education/pupil_records/contracts/gold/gold_fact_ehc_plan.yaml) |
| School applications | Applications received. | [`gold_fact_school_application`](../contracts/education/school_admissions/contracts/gold/gold_fact_school_application.yaml) |
| Priority homes not reached in an emergency | Homes to check first that nobody has reached. | [`gold_emergency_priority_home`](../contracts/emergency/emergency_response/contracts/gold/gold_emergency_priority_home.yaml) |
| Homes affected by emergencies | Homes inside a cordon. | [`gold_fact_emergency_incident`](../contracts/emergency/emergency_response/contracts/gold/gold_fact_emergency_incident.yaml) |
| Missed bins | Missed bins reported. | [`gold_fact_collection`](../contracts/environment/waste_collection/contracts/gold/gold_fact_collection.yaml) |
| Scheduled collections (hundred thousands) | Household collections due, in hundreds of thousands. | [`gold_fact_collection`](../contracts/environment/waste_collection/contracts/gold/gold_fact_collection.yaml) |
| Missed bins per 100,000 collections | Missed bins for every 100,000 household collections due. | [`gold_fact_collection`](../contracts/environment/waste_collection/contracts/gold/gold_fact_collection.yaml) |
| Service spending | Money spent by services, pounds (a positive figure). | [`gold_fact_spend`](../contracts/finance/general_ledger/contracts/gold/gold_fact_spend.yaml) |
| Homes with open damp cases | Council homes with a damp and mould repair open. | [`gold_damp_risk`](../contracts/housing/damp_reports/contracts/gold/gold_damp_risk.yaml) |
| Overdue fire safety actions | Fire safety actions still open after their due date. | [`gold_fact_fire_action`](../contracts/housing/fire_safety/contracts/gold/gold_fact_fire_action.yaml) |
| Rent collected | Rent paid, pounds. | [`gold_fact_rent_monthly`](../contracts/housing/housing_management/contracts/gold/gold_fact_rent_monthly.yaml) |
| Rent charged | Rent charged, pounds. | [`gold_fact_rent_monthly`](../contracts/housing/housing_management/contracts/gold/gold_fact_rent_monthly.yaml) |
| Rent collection rate | Rent paid divided by rent charged. | [`gold_fact_rent_monthly`](../contracts/housing/housing_management/contracts/gold/gold_fact_rent_monthly.yaml) |
| Repairs completed on time | Completed repairs within target. | [`gold_fact_repair_job`](../contracts/housing/repairs/contracts/gold/gold_fact_repair_job.yaml) |
| Repairs completed | Completed repairs. | [`gold_fact_repair_job`](../contracts/housing/repairs/contracts/gold/gold_fact_repair_job.yaml) |
| Repairs completed on time rate | Repairs completed within target, divided by repairs completed. | [`gold_fact_repair_job`](../contracts/housing/repairs/contracts/gold/gold_fact_repair_job.yaml) |
| Homes without a current survey | Council homes not surveyed in the last five years. | [`gold_fact_home_condition`](../contracts/housing/stock_condition/contracts/gold/gold_fact_home_condition.yaml) |
| Homes proven decent | Council homes whose latest accepted survey passed the Decent Homes Standard. | [`gold_fact_home_condition`](../contracts/housing/stock_condition/contracts/gold/gold_fact_home_condition.yaml) |
| Council homes | Every council home, surveyed or not. | [`gold_fact_home_condition`](../contracts/housing/stock_condition/contracts/gold/gold_fact_home_condition.yaml) |
| Homes with a recorded result | Council homes whose latest accepted survey recorded pass or fail. | [`gold_fact_home_condition`](../contracts/housing/stock_condition/contracts/gold/gold_fact_home_condition.yaml) |
| Proven decent homes rate | Homes proven decent divided by every council home. A home with no result counts as not proven. | [`gold_fact_home_condition`](../contracts/housing/stock_condition/contracts/gold/gold_fact_home_condition.yaml) |
| Decent rate of surveyed homes | An alternative, not the agreed rate: it leaves out homes with no result, so it reads higher while results are missing. | [`gold_fact_home_condition`](../contracts/housing/stock_condition/contracts/gold/gold_fact_home_condition.yaml) |
| Active parking permits | Permits in force. | [`gold_fact_parking_permit`](../contracts/parking/parking_permits/contracts/gold/gold_fact_parking_permit.yaml) |
| Penalty charges issued | Notices issued, less those cancelled. | [`gold_fact_penalty_charge`](../contracts/parking/penalty_charges/contracts/gold/gold_fact_penalty_charge.yaml) |
| Penalty charges paid | Notices with a payment. | [`gold_fact_penalty_charge`](../contracts/parking/penalty_charges/contracts/gold/gold_fact_penalty_charge.yaml) |
| Penalty charge payment rate | Notices paid, divided by notices issued and not cancelled. | [`gold_fact_penalty_charge`](../contracts/parking/penalty_charges/contracts/gold/gold_fact_penalty_charge.yaml) |
| Complaints answered on time | Complaints answered by their due date. | [`gold_fact_complaint`](../contracts/residents/contact_crm/contracts/gold/gold_fact_complaint.yaml) |
| Complaints answered | Complaints answered. | [`gold_fact_complaint`](../contracts/residents/contact_crm/contracts/gold/gold_fact_complaint.yaml) |
| Complaints answered on time rate | Answered complaints answered by their due date, divided by answered complaints. | [`gold_fact_complaint`](../contracts/residents/contact_crm/contracts/gold/gold_fact_complaint.yaml) |
| Requests resolved at first contact | Closed requests the first contact resolved. | [`gold_fact_request`](../contracts/residents/contact_crm/contracts/gold/gold_fact_request.yaml) |
| Closed requests | Requests closed. | [`gold_fact_request`](../contracts/residents/contact_crm/contracts/gold/gold_fact_request.yaml) |
| First-contact resolution | Closed requests resolved on the first contact, divided by closed requests. | [`gold_fact_request`](../contracts/residents/contact_crm/contracts/gold/gold_fact_request.yaml) |
| People with a golden record | People, after second records are merged. | [`gold_golden_record`](../contracts/residents/golden_record/contracts/gold/gold_golden_record.yaml) |
| Duplicate resident records merged | Contact centre records merged into an older one. | [`gold_golden_record`](../contracts/residents/golden_record/contracts/gold/gold_golden_record.yaml) |
| People with another address reported | People with a possible match at a different address. | [`gold_golden_record`](../contracts/residents/golden_record/contracts/gold/gold_golden_record.yaml) |
| Person matches waiting for review | Possible matches a person must decide. | [`gold_person_match`](../contracts/residents/golden_record/contracts/gold/gold_person_match.yaml) |
| Council tax collected | Paid against the month's instalment, pounds. | [`gold_fact_ct_account_monthly`](../contracts/revenues/council_tax/contracts/gold/gold_fact_ct_account_monthly.yaml) |
| Council tax billed | Instalments due, pounds. | [`gold_fact_ct_account_monthly`](../contracts/revenues/council_tax/contracts/gold/gold_fact_ct_account_monthly.yaml) |
| Council tax collection rate | Collected divided by billed. | [`gold_fact_ct_account_monthly`](../contracts/revenues/council_tax/contracts/gold/gold_fact_ct_account_monthly.yaml) |
| Claims checked for fraud | Claims compared with who lives at the address. | [`gold_fraud_check`](../contracts/revenues/fraud_prevention/contracts/gold/gold_fraud_check.yaml) |
| Claims for fraud review | Claims an investigator should look at. | [`gold_fraud_check`](../contracts/revenues/fraud_prevention/contracts/gold/gold_fraud_check.yaml) |

### Where the ontology has gaps

- **Residents and electors** share no key. They are matched by name and date of birth, and any match can be wrong.
- **Council tax accounts** name the people who pay, not their resident number.
- **Care visits** come from two providers. The concept points at one layout; the other sits in [`silver_care_providers_homeline_shift`](../contracts/care/care_providers/contracts/silver/silver_care_providers_homeline_shift.yaml).
- **Parking fines** link to a vehicle and a street, not to a person.

Each gap is a question for the owning team.

## The story: "Someone lives there. Why is nobody paying?"

**1. The question.** Revenues suspects some homes have no council tax account. Open [`gold_property_billing_check`](../contracts/revenues/council_tax/contracts/gold/gold_property_billing_check.yaml): one row for each home, with the result of the check.

**2. Where the evidence comes from.** Revenues holds accounts and instalments. Residents holds the electoral register and Housing holds tenancies. Each `_domain.yaml` names the accountable owner.

**3. What it does not say.** A home with no sign of anyone is shown as unconfirmed, not as empty. Someone who rents privately and is not on the register cannot be seen. A flag starts a check by a person. It never creates a bill.

**4. A second check.** [`gold_single_person_discount_check`](../contracts/revenues/council_tax/contracts/gold/gold_single_person_discount_check.yaml) counts the adults on the register, less those who do not count, such as full-time students. A discount that still looks wrong goes to review with the reason.

**5. Change it safely.** The team wants to allow a month after someone moves in. That is a change to one contract, reviewed in a pull request.

## What this is not

LakeCouncil is a reference project with synthetic data. It shows the pattern. It does not prove production performance, financial accuracy or regulatory compliance.
