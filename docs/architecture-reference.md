# Architecture and reference

[Back to the README](../README.md)

Every table is defined once, in a contract. People, AI agents and the pipeline all read that contract.

## The estate

| Domain | System | Bronze | Silver | Gold |
| --- | --- | --- | --- | --- |
| Asset Management | asset track | 4 | 4 | 2 |
| Care | adult social care | 3 | 3 | 4 |
| Care | care providers | 2 | 2 | 0 |
| Care | childrens social care | 2 | 2 | 2 |
| Corporate Services | info request | 1 | 1 | 1 |
| Education | pupil records | 3 | 3 | 2 |
| Education | school admissions | 2 | 2 | 2 |
| Emergency | emergency response | 3 | 3 | 2 |
| Environment | vehicle trackers | 1 | 1 | 1 |
| Environment | waste collection | 3 | 3 | 1 |
| Finance | general ledger | 2 | 2 | 1 |
| Finance | open data | 0 | 0 | 1 |
| Finance | procurement | 5 | 5 | 3 |
| Finance | statutory reporting | 0 | 0 | 1 |
| Housing | building sensors | 1 | 1 | 1 |
| Housing | contractor updates | 2 | 2 | 0 |
| Housing | damp reports | 1 | 1 | 1 |
| Housing | fire safety | 2 | 2 | 1 |
| Housing | housing management | 4 | 4 | 1 |
| Housing | housing options | 2 | 2 | 1 |
| Housing | repairs | 4 | 4 | 2 |
| Housing | stock condition | 1 | 1 | 1 |
| Infrastructure | road watch | 1 | 1 | 1 |
| Parking | parking permits | 1 | 1 | 1 |
| Parking | penalty charges | 2 | 2 | 1 |
| Places | address register | 3 | 3 | 2 |
| Places | street works | 1 | 1 | 0 |
| Planning | planning cases | 1 | 1 | 1 |
| Public Health | health insight | 1 | 1 | 1 |
| Reference | internal | 0 | 0 | 1 |
| Regulatory Services | civic licence | 2 | 2 | 1 |
| Residents | contact crm | 4 | 4 | 3 |
| Residents | electoral register | 1 | 1 | 0 |
| Residents | golden record | 0 | 0 | 2 |
| Residents | household register | 1 | 1 | 1 |
| Residents | online forms | 1 | 1 | 1 |
| Revenues | benefits | 2 | 2 | 1 |
| Revenues | business rates | 1 | 1 | 1 |
| Revenues | council tax | 5 | 5 | 4 |
| Revenues | fraud prevention | 0 | 0 | 1 |
| Revenues | payments | 1 | 1 | 0 |
| Revenues | valuation list | 1 | 1 | 0 |
| Workforce | people hub | 2 | 2 | 1 |

Bronze holds files as received. Silver holds typed, cleaned and checked rows. Gold holds facts, dimensions and products. Storage is one lakehouse per domain. A row that fails a rule goes to the domain's `quarantine` tables with the rule it broke.

## Run order

The orchestrator runs one system at a time. A system runs after every system it reads from.

| Step | System | Runs |
| --- | --- | --- |
| 1 | Reference / internal | Every layer |
| 2 | Places / address register | Every layer |
| 3 | Places / street works | Every layer |
| 4 | Residents / online forms | Every layer |
| 5 | Residents / electoral register | Every layer |
| 6 | Residents / contact crm | Every layer |
| 7 | Housing / housing management | Every layer |
| 8 | Housing / contractor updates | Every layer |
| 9 | Housing / repairs | Every layer |
| 10 | Housing / building sensors | Every layer |
| 11 | Housing / damp reports | Every layer |
| 12 | Housing / stock condition | Every layer |
| 13 | Housing / fire safety | Every layer |
| 14 | Revenues / valuation list | Every layer |
| 15 | Revenues / benefits | Every layer |
| 16 | Revenues / payments | Every layer |
| 17 | Revenues / council tax | Every layer |
| 18 | Care / care providers | Every layer |
| 19 | Care / adult social care | Every layer |
| 20 | Care / childrens social care | Every layer |
| 21 | Environment / waste collection | Every layer |
| 22 | Environment / vehicle trackers | Every layer |
| 23 | Education / school admissions | Every layer |
| 24 | Education / pupil records | Every layer |
| 25 | Parking / parking permits | Every layer |
| 26 | Parking / penalty charges | Every layer |
| 27 | Emergency / emergency response | Every layer |
| 28 | Residents / golden record | Every layer |
| 29 | Revenues / fraud prevention | Every layer |
| 30 | Finance / general ledger | Every layer |
| 31 | Finance / statutory reporting | Every layer |
| 32 | Finance / open data | Every layer |
| 33 | Asset Management / asset track | Every layer |
| 34 | Corporate Services / info request | Every layer |
| 35 | Finance / procurement | Every layer |
| 36 | Housing / housing options | Every layer |
| 37 | Infrastructure / road watch | Every layer |
| 38 | Planning / planning cases | Every layer |
| 39 | Public Health / health insight | Every layer |
| 40 | Regulatory Services / civic licence | Every layer |
| 41 | Residents / household register | Every layer |
| 42 | Revenues / business rates | Every layer |
| 43 | Workforce / people hub | Every layer |

### What reads across systems

| System | Reads from |
| --- | --- |
| Care / adult social care | Residents / contact crm, Care / care providers |
| Emergency / emergency response | Residents / contact crm, Care / adult social care, Places / address register |
| Finance / open data | Finance / general ledger |
| Finance / procurement | Finance / general ledger |
| Finance / statutory reporting | Education / pupil records, Care / childrens social care, Revenues / council tax |
| Housing / damp reports | Housing / repairs, Housing / building sensors |
| Housing / repairs | Housing / contractor updates |
| Housing / stock condition | Housing / housing management |
| Parking / penalty charges | Parking / parking permits |
| Residents / golden record | Residents / contact crm, Residents / electoral register, Revenues / council tax, Parking / parking permits, Education / school admissions |
| Residents / household register | Residents / golden record |
| Residents / online forms | Places / address register |
| Revenues / business rates | Regulatory Services / civic licence |
| Revenues / council tax | Revenues / payments, Residents / electoral register, Housing / housing management, Places / address register, Residents / contact crm |
| Revenues / fraud prevention | Residents / electoral register, Residents / contact crm, Revenues / council tax, Education / school admissions, Housing / housing management, Revenues / benefits, Parking / parking permits |

## Where things live

| Path | What it holds |
| --- | --- |
| `contracts/<domain>/_domain.yaml` | Owner, service levels, data products, concepts and relationships |
| `contracts/<domain>/<system>/_system.yaml` | Storage, write strategy and the list of contracts |
| `contracts/<domain>/<system>/contracts/<layer>/` | One contract per table |
| `platform/fabric/` | What deploys and runs the contracts on Microsoft Fabric |
| `platform/reports/` | Power BI semantic model and report |
| `docs/` | These guides |

Settings are inherited: domain, then system, then contract. Each level overrides the one above.

## Naming

| Item | Pattern | Example |
| --- | --- | --- |
| Contract | `<layer>_<system>_<entity>` | `silver_asset_track_asset` |
| Gold | `gold_dim_`, `gold_fact_` | `gold_fact_care_package_monthly` |
| Pipeline | `pl_data_<domain>_<system>` | `pl_data_care_adult_social_care` |
| Added columns | `_lakelogic_*` | `_lakelogic_run_id` |

## Add a source system

1. Copy a `_system.yaml` to `contracts/<domain>/<system>/` and set its storage.
2. Add Bronze, Silver and Gold contracts, and list each with its `depends_on`.
3. Copy a data pipeline in `platform/fabric` and change the domain and system.
4. Add it to the mesh orchestrator after the systems it reads.
5. Run `python platform/scripts/validate_release.py`.
