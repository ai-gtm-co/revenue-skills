# Opportunity stage evidence input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `max_age_days` (days).

- **deals** uses `id` (stable ID), `stage` (stable ID), `entered` (ISO date), `next_step` (ISO date or null), `amount` (minor units).
- **rules** uses `id` (stable ID), `stage` (stable ID), `criterion` (stable ID).
- **proof** uses `id` (stable ID), `deal` (stable ID), `criterion` (stable ID), `observed` (ISO date), `through` (ISO date).

Rules describe each required criterion for a stage. Evidence must fall between the current entry and the reporting cut, remain unexpired and match the deal and criterion. Age equal to the limit is allowed. A next step due today is current.

## Challenge the result

The buyer confirmation on O1 predates its latest stage entry. O2 has a current next step. Replacing the old confirmation with a verified new one restores the entire 140,000-unit review population.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-stage-integrity/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
