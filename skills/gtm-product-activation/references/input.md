# Trial activation review input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `cut_minute` (UTC minute), `horizon_minutes` (positive integer).

- **trials** uses `id` (stable ID), `start` (UTC minute).
- **events** uses `id` (stable ID), `trial` (stable ID), `kind` (setup / value), `at` (UTC minute).

Events use integer minute offsets from the same origin as cut_minute. Setup must precede value strictly. Both must fall before start plus horizon_minutes. Events after the reporting cut or before a trial starts invalidate the input. A value event with no earlier setup is an exception.

## Challenge the result

T2 records value before setup. The corrected telemetry restores the earlier setup. T3 remains immature on both reads and never enters the mature denominator.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-product-activation/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
