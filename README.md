# LakeCouncil: A governed public sector lakehouse on Microsoft Fabric

**Do residents get the right service and the right bill, when the same person appears differently in every council system?**

A runnable reference project for reporting, analytics and AI, powered by LakeLogic and executable data contracts.

LakeCouncil is a fictional English local council, and all its data is synthetic. It collects council tax, is landlord to council tenants, takes adult social care referrals, collects waste and answers residents through a contact centre. Schools and planning are out of scope. No real resident, property, organisation or identifier appears anywhere in this repository.

**LakeLogic Core standardises ingestion, transformation, validation and materialisation through executable data contracts.** Schemas, ownership, quality rules, classification, retention and de-duplication sit with the processing definitions, so every source follows the same pattern.

[The full blueprint](docs/blueprint.md) is the design this repository was built from.

## What is in it

| | |
| --- | --- |
| Domains | Residents, Places, Revenues, Housing, Care, Environment, Finance, plus Reference. One lakehouse per domain. |
| Systems | 19 source systems, one outbound feed (`finance/open_data`) and the built-in calendar (`reference/internal`) |
| Contracts | 102: 39 Bronze, 39 Silver, 24 Gold |
| Sources | CSV, JSON (BrightFix repair events), NDJSON streams (web forms, home sensors, bin lorry GPS), XML (street works permits), a fixed-width valuation list with header and trailer, and PDF documents read by extraction (council tax support evidence, damp inspections) |
| Metrics | Council tax collection rate, Rent collection rate, Repairs completed on time rate, Homes with open damp cases, Missed bins per 100,000 collections, First-contact resolution, Complaints answered on time rate, Care hours invoiced but not delivered, plus supporting counts. Each name is owned by exactly one Gold contract. |
| Report | `platform/reports/`: a DirectQuery semantic model and a four-page council services report |

## What you can learn

| Your focus | What to inspect |
| --- | --- |
| Billing | `property_billing_check`: every residential property, occupied (an elector registered or a tenancy active) against the council tax accounts open on it. `single_person_discount_check`: adults on the register, less those disregarded (full-time students, carers). |
| Matching | `resident_match`: residents matched to electors and to council tax liable people by name and date of birth, with no shared key. `address_match`: free-text web addresses tied to a property reference. |
| Repairs | `fact_repair_job`: hours taken less hours paused, against the priority's target, and whether the contractor reported completion. Ashby (CSV) and BrightFix (JSON) report the same thing in their own layouts. |
| Damp | `fact_home_conditions_daily` and `damp_risk`: sensors, repairs and inspections together; a home humid for two weeks with no case is flagged. |
| Care | `fact_care_package_monthly` and `care_invoice_check`: hours delivered against invoiced, from two providers with different layouts (hours, minutes). A visit after the package ended counts as invoiced, never delivered. |
| Governance | Names, contact details, dates of birth and resident, elector and care person numbers carry `pii` and a classification. Care reasons, needs and case notes are `sensitive` and `phi` (special category), stay in the care domain and are kept 8 years after care ends. Contact history is erased after 2 years. Gold holds no names or contact details. |
| Platform delivery | Fabric data pipelines per system, a mesh orchestrator, and one variable library for every environment |

## Layout

| Path | What it holds |
| --- | --- |
| `contracts/<domain>/<system>/contracts/<layer>/` | The OLC contracts. `_domain.yaml` and `_system.yaml` register them. |
| `platform/fabric/` | Fabric items: data pipelines, notebooks, the variable library, `deploy.py`, the contract validator and structure tests |
| `platform/reports/` | Semantic model (TMDL) and report, with `make_report.py` and `deploy_to_fabric.py` |
| `platform/scripts/validate_release.py` | Static checks that run in CI without Fabric |
| `scripts/council_data/` | The council data generator: planted problems, reconciliation and expected metric figures |
| `scripts/synthetic/` | Plain contract-shaped sample rows for every Bronze table |
| `docs/blueprint.md` | The design |

## Run the example

Before you start, you need:

- A Fabric capacity and a workspace you administer (or one `deploy.py` may create).
- `az login` as that workspace's admin, and `pip install pyyaml requests`.
- A budget for capacity usage.

Landing paths name no workspace: every `_system.yaml` lands files at
`abfss://{project_root}@onelake.dfs.fabric.microsoft.com/{domain_catalog_prefix}_{domain}.Lakehouse/Files/landing/{system}`,
and the variable library supplies `project_root` and the prefix per environment.

```bash
cd platform/fabric
python deploy.py --workspace <workspace> --lakehouse <lakehouse> [--capacity <guid>]
```

Then run **`pl_data_00_mesh_orchestrator`**. It seeds each system's landing folder with sample rows generated from its Bronze contract, then runs every system's Bronze, Silver and Gold in dependency order: places, residents, housing, revenues, care, environment, finance.

**Check parameters before running or rerunning:** demo pipelines can reset selected layers. Do not run reset-oriented pipelines against production tables.

### Generate the council data

The contract seed gives every table plain sample rows. For the planted problems and the expected figures, use the council generator:

```bash
cd scripts/council_data
python -m generators.generate --scale demo --out ../../data      # 1 Oct to 30 Nov 2026
python -m pytest tests -q
```

Scales: `demo` (1,200 properties, 150 tenancies, 600 repairs, 36 care packages), `integration` (ten times that) and `benchmark` (120,000 properties, 15,000 tenancies, 60,000 repairs). The same seed reproduces the same files. `data/manifest.json` lists each planted problem with its keys and expected outcome, and the expected metric figures.

Files land as `data/landing/<domain>/<system>/<table>/y_YYYY/m_MM/d_DD/h_HH/`, the layout every Bronze contract reads. To run them on Fabric, copy each `<system>/<table>/` folder into `Files/landing/<system>/<table>/` of that domain's lakehouse, then run the system pipelines (or the orchestrator).

Expected figures at demo scale (seed 20261207): council tax collection rate 90.2%; rent collection rate 92.6%; repairs completed on time 94.2%; 8 homes with open damp cases; 216.5 missed bins per 100,000 collections; first-contact resolution 70.1%; complaints answered on time 80.5%; 19.5 care hours invoiced but not delivered.

### Planted problems

| # | Problem | Where it is caught |
| --- | --- | --- |
| 1 | An occupied property with no council tax account | `property_billing_check`: `occupied_not_billed` |
| 2 | Two council tax accounts open on one property | `property_billing_check`: `billed_twice` |
| 3 | A single person discount where the register shows two adults | `single_person_discount_check`: `two_adults_on_register` |
| 4 | An emergency repair completed after its 24-hour target | `fact_repair_job`: `completed_on_time = false` |
| 5 | A repair marked complete with no completion update from the contractor | `fact_repair_job`: `has_contractor_completion = false` |
| 6 | A care provider invoicing a shift for a package that had ended | `care_invoice_check`: `package_ended` |
| 7 | A free-text address that matches no property | `address_match`: `no_matching_property` |
| 8 | A home above 70% humidity for weeks with no damp case | `damp_risk`: `high_humidity_no_case` |
| 9 | A resident's care details in a housing contact record | Quarantined in `silver_contact_crm_contact` |

Valid edge cases that must pass: two adults where one is a full-time student (the discount stays valid), and an emergency repair paused for a tenant-requested appointment (on time once the pause is taken off). The manifest also lists the patterns exercised, such as a duplicate web report withdrawn at the source (kept with `is_deleted`), band changes, ended tenancies and closed accounts kept with their status.

## The report

`sm_lakecouncil_services` reads eleven Gold tables over each domain lakehouse's SQL endpoint (DirectQuery). Its measures use the same definitions as the contract metrics, so a figure in the report matches the figure LakeLogic shows for the same name. `rpt_lakecouncil_services` has four pages, each with a date range and dimension slicers:

| Page | The question it answers |
| --- | --- |
| Services Overview | How much council tax is collected, how many repairs are on time, how many homes have damp, and how much care is invoiced but not delivered |
| Homes & Wards | Repairs, damp and billing by ward and street, and each contractor against its targets |
| Exceptions | The checks that found a problem: homes billed wrongly, repairs closed with no contractor update, care invoiced after a package ended, humid homes with no damp case |
| Council Tax Reconciliation | Billed to collected, band by band, as a waterfall |

```bash
python platform/reports/make_report.py                       # regenerate report.json after editing the pages
python platform/reports/deploy_to_fabric.py --help           # publish the model and report to a workspace
```

## Check it without Fabric

```bash
python platform/scripts/validate_release.py
python platform/fabric/olc/validate_contracts.py     # needs lakelogic
python -m pytest platform/fabric/tests -q
```

## Not covered

- Nothing here has run on Fabric yet. Gold SQL uses Spark functions (`ADD_MONTHS`, `TRUNC`, `DATE_SUB`, window functions) and links to tables in other domains' lakehouses, so it cannot run on the local Polars engine; the generator tests recompute every Gold check and figure from the files instead.
- Gold reads other domains' Silver, so domains must run in the orchestrator's order; running one system alone needs the others loaded first.
- Contact centre transcripts, damp photos, the building sensors' device registry and care case notes as documents are not generated; case notes are a column.
- Contractor updates and care returns land as one Silver table per layout (mapped to the same column names), not one `repair_update` or `care_delivered` table. The spec's `ct_band` is `silver_valuation_list_valuation_band`, `round`/`collection` keep their system prefix, and there is no `dim_service`.
- Occupancy means an elector registered or a council tenancy active; private tenants who are not registered are invisible to the billing check.
- The erasure of contact history after the retention period is declared in the contracts (`P2Y`), not demonstrated with a planted record.
- The report's Ward slicer filters homes (repairs, damp, billing). Council tax accounts and care packages carry no address, so ward cannot filter them.
- Council tax bands and charges are illustrative, not any council's or the valuation office's file layout.

This repository is [Apache 2.0 licensed](LICENSE); retain the required notices when reusing it.

## How to deploy

`.github/workflows/lakehouse.yml` is this repository's one pipeline. On every pull request and every push to `main` it validates the project and scans it for secrets. A merge to `main` deploys to `dev`. `prod` deploys only by hand (Actions, Lakehouse, Run workflow), and only after a required reviewer approves it - **once you add that approval below. Until then it deploys without waiting.**

Before the first deploy, set up one Microsoft Entra app registration per environment. The pipeline signs in as it with GitHub's own short-lived token, so no password is stored anywhere.

1. Once per tenant, a Fabric administrator turns on **Service principals can call Fabric public APIs** (Admin portal → Tenant settings → Developer settings; older tenants call it *Service principals can use Fabric APIs*), for everyone or for a security group holding these app registrations.
2. Create one Fabric workspace per environment (`dev`, `prod`) on a capacity. The deploy creates the lakehouse and every item inside the workspace, but not the workspace itself.
3. In Microsoft Entra ID, register an app for `dev`. Under Certificates & secrets → **Federated credentials**, add one for GitHub Actions: organization and repository `LakeLogic/lakecouncil-public-sector-microsoft-fabric-governed-lakehouse`, entity **Environment**, name `dev` (subject `repo:LakeLogic/lakecouncil-public-sector-microsoft-fabric-governed-lakehouse:environment:dev`, audience `api://AzureADTokenExchange`). Then give that app's service principal the **Admin** role on the `dev` Fabric workspace, and on no other.
4. In Microsoft Entra ID, register an app for `prod`. Under Certificates & secrets → **Federated credentials**, add one for GitHub Actions: organization and repository `LakeLogic/lakecouncil-public-sector-microsoft-fabric-governed-lakehouse`, entity **Environment**, name `prod` (subject `repo:LakeLogic/lakecouncil-public-sector-microsoft-fabric-governed-lakehouse:environment:prod`, audience `api://AzureADTokenExchange`). Then give that app's service principal the **Admin** role on the `prod` Fabric workspace, and on no other.
5. In `LakeLogic/lakecouncil-public-sector-microsoft-fabric-governed-lakehouse`: Settings → Environments → **New environment** `dev`. Add the variables `AZURE_TENANT_ID`, `AZURE_CLIENT_ID` (that app's application ID), `FABRIC_WORKSPACE` (the `dev` workspace's name) and `FABRIC_LAKEHOUSE` (the lakehouse name, or with a lakehouse per domain the prefix of each one).
6. In `LakeLogic/lakecouncil-public-sector-microsoft-fabric-governed-lakehouse`: Settings → Environments → **New environment** `prod`. Add the variables `AZURE_TENANT_ID`, `AZURE_CLIENT_ID` (that app's application ID), `FABRIC_WORKSPACE` (the `prod` workspace's name) and `FABRIC_LAKEHOUSE` (the lakehouse name, or with a lakehouse per domain the prefix of each one). Tick **Required reviewers** and add the people who approve a production deploy: GitHub creates an environment on its first run **without reviewers**, so without this `prod` deploys with no approval. On a private repository GitHub offers required reviewers only on its paid plans (Team or Enterprise); on the Free plan there is no approval to add.

The deploy runs `platform/fabric/deploy.py --environment <env>`: it creates the lakehouses if missing, uploads the contracts, and creates or updates the notebooks and pipelines. The pipelines then run as that environment, against its lakehouse.

If your security team has not set up federation yet, add an environment secret `AZURE_CLIENT_SECRET` (a client secret for the same app) instead of the federated credential; the pipeline then signs in with it.

Until an environment has its variables, its deploy fails and says which are missing; validation and the secret scan still run. LakeLogic does not store these credentials.
