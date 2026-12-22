# Campaign credit reconciliation input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `lookback_days` (days).

- **opportunities** uses `id` (stable ID), `account` (stable ID), `created` (ISO date), `amount` (minor units).
- **touches** uses `id` (stable ID), `account` (stable ID), `campaign` (stable ID), `at` (ISO date), `eligible` (boolean).

Eligible touches are on the same account and in the inclusive interval ending on creation. Each distinct campaign receives equal weight per opportunity. Allocate remaining minor units by descending fractional remainder and then stable campaign ID. An account can create multiple distinct opportunities.

## Challenge the result

Three touches on O1 represent two campaigns. Its 10,001 units split 5,001 and 5,000. The only A2 touch occurs after creation. Moving it into the verified window makes all 14,001 units attributable.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-campaign-attribution/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
