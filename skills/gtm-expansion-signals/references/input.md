# Expansion readiness input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `min_usage_bps` (basis points), `window_days` (positive integer).

- **accounts** uses `id` (stable ID), `purchased` (positive integer), `incident` (boolean).
- **usage** uses `id` (stable ID), `account` (stable ID), `start` (ISO date), `end` (ISO date), `seats` (positive integer), `active` (count), `method` (stable ID), `complete` (boolean).

Each account has two adjacent, complete windows of equal length. Window end dates are inclusive and the current window ends at as_of. Count each distinct seat once per window. Utilization above entitlement needs reconciliation. A missing period, changed method or inconsistent seat count blocks the account.

## Challenge the result

A1 sustains at least 90% usage in both periods but has an unresolved service incident. The repaired case includes its verified resolution. A2 has available seats and never becomes an expansion signal.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-expansion-signals/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
