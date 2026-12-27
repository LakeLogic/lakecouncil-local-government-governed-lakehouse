# Housing controls for the Fabric demonstration

This is synthetic LakeCouncil data. Agree policy versions, keys, restricted access and source freshness with the service owner before using it with real records.

## Run and migration

Use a clean demo workspace or migrate the Gold schemas before refreshing. Regenerate the complete synthetic landing set and run the mesh in order. Refresh the Power BI model after Gold. Do not mix earlier fixtures with the new service policy and work order snapshots. Use a single writer while running the demonstration.

The Housing registries now include three additional Bronze and Silver pairs. A service standard applies from its start day up to but excluding its end day. Work order detail supplies the latest assignment route, attendance, make-safe time and snapshot timestamp. Rent adjustments supply signed opening balances, debits and credits. Reconcile each opening balance to the authoritative account before a live run.

## Interpret the results

- The service clock uses elapsed time through the applicable milestone. The sample uses make-safe for emergency and urgent work, and completion for routine and planned work. This is a simplified illustration. Distinct working calendars, pauses, category overrides, reassignment history and follow-up deadlines require agreement.
- Completion performance is separate and deducts recorded pauses. Service status uses gross elapsed time. An open paused job without a milestone needs review. A missing or overlapping policy, inconsistent target or impossible timestamp is invalid. Review missing milestones separately.
- External evidence is matched on provider and job within the snapshot window. A later update can change evidence without changing the job. Internal work needs no contractor evidence. The snapshot is the point of evaluation, not the wall clock.
- A humid episode must reach the latest observed day across the feed. Cases without sensor readings remain visible. The 14-day indicator is a review trigger, never a safety decision. Monitor source staleness separately. Homes without readings or open cases need a property register for complete population coverage.
- Monthly rent output covers posted months, including payment-only activity. A positive closing balance is shown as arrears for the synthetic example. Credits remain visible in closing balance. It does not decide whether debt is legally due.
- Full source reads for the four affected Gold calculations avoid a primary-only watermark missing changed secondary inputs. Existing merge behaviour does not remove records deleted upstream. Test late updates, deletion handling and cost in Fabric. Snapshot Silver data must be complete for the calculation period.
- The daily Housing refresh defaults are 24, 25 and 26 hours. Processing timestamps alone cannot prove source freshness. Confirm the reporting window and measure source age separately.

## Regression and live acceptance

Install pytest, PyYAML, DuckDB, LakeLogic Core and its OLC dependency. Run python -m pytest scripts/council_data/tests platform/fabric/tests and python platform/fabric/olc/validate_contracts.py. The Housing tests run the Gold queries locally with date adapters. They do not exercise Spark or DAX.

Before a pilot, verify tenant-specific Denodo 9 views and permissions, historical rule results, restricted drill-through, Power BI totals, quarantine evidence, and replay an unchanged repair after inserting a contractor event. Validate service definitions with the council's housing team against its published service standards and repairs contractors.

