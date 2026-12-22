# Lead response clock input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `cut_minute` (UTC minute), `target_minutes` (positive integer).

- **leads** uses `id` (stable ID), `queue` (stable ID), `arrived` (UTC minute).
- **shifts** uses `id` (stable ID), `queue` (stable ID), `start` (UTC minute), `end` (UTC minute).
- **replies** uses `id` (stable ID), `lead` (stable ID), `at` (UTC minute), `kind` (bot / human).

All minute values are integer offsets from midnight UTC on as_of. Use a single cut and half-open staffed windows [start, end). A response exactly at the target is on time. An unanswered lead at the target needs attention now. Missing or overlapping shift coverage stops the report.

## Challenge the result

A bot acknowledges L1 almost immediately. The human response takes 20 staffed minutes around a closure. L2 has waited 30 staffed minutes without a human reply. Restoring its verified minute 650 reply clears the hold.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-lead-response/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
