# Pipeline coverage stress test input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `period_end` (ISO date), `required_bps` (positive integer).

- **teams** uses `id` (stable ID), `target` (minor units), `booked` (minor units).
- **deals** uses `id` (stable ID), `team` (stable ID), `close` (ISO date), `amount` (minor units), `supported` (boolean).

A team has one target and booked value for the same period and currency. Include supported deals with a close date from the cut through period_end, inclusive. Required coverage is expressed in basis points of the remaining target, where 20,000 means twice the remaining amount. Stress removes the single largest eligible amount.

## Challenge the result

A remaining target of 50,000 has 120,000 in supported deals. Losing the largest leaves 40,000 against a 100,000 coverage requirement. The repaired scenario adds a separately verified 60,000 opportunity.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-pipeline-coverage/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
