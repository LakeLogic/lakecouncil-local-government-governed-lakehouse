# Follow a data product

[Back to the README](../README.md)

**Which homes have someone living there and no council tax account?**

The answer needs four domains: Places lists the homes, Residents holds the electoral register, Housing holds the tenancies and Revenues holds the accounts. Each keeps its own contract. One Gold table compares them.

## The steps

| Step | Contract | What to look at |
| --- | --- | --- |
| 1 | [`silver_address_register_property`](../contracts/places/address_register/contracts/silver/silver_address_register_property.yaml) | Every home once |
| 2 | [`silver_electoral_register_elector`](../contracts/residents/electoral_register/contracts/silver/silver_electoral_register_elector.yaml) | Who is registered at each address |
| 3 | [`silver_housing_management_tenancy`](../contracts/housing/housing_management/contracts/silver/silver_housing_management_tenancy.yaml) | Which council homes are let |
| 4 | [`silver_council_tax_ct_account`](../contracts/revenues/council_tax/contracts/silver/silver_council_tax_ct_account.yaml) | Which accounts are open |
| 5 | [`gold_property_billing_check`](../contracts/revenues/council_tax/contracts/gold/gold_property_billing_check.yaml) | The comparison and its result |

## Query the result

One row is: one home.

```sql
SELECT billing_status, COUNT(*) AS homes
FROM lakecouncil_revenues.gold.gold_property_billing_check
GROUP BY billing_status
ORDER BY homes DESC;
```

Change the lakehouse name for your deployment. A finished run does not prove the figures: check row counts and the quarantine tables.

## Try a reviewed change

Open [`gold_property_billing_check`](../contracts/revenues/council_tax/contracts/gold/gold_property_billing_check.yaml). It treats an active tenancy or a registered elector as a sign that someone lives there. Remove the tenancy rule on a branch, run the Revenues pipeline in a demo environment, and compare the counts.

Make the change on a branch and open a pull request. With LakeLogic Platform you can ask for it in plain English; it still arrives as a pull request that a person reviews.
