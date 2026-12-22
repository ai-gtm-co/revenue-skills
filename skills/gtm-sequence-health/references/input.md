# Outbound sequence health input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `max_messages` (positive integer), `max_bounce_bps` (basis points), `max_complaint_bps` (basis points), `window_days` (positive integer).

- **messages** uses `id` (stable ID), `person` (stable ID), `sequence` (stable ID), `at` (ISO date), `outcome` (delivered / bounce / complaint / pending).

The export covers one declared window. A hard bounce or complaint is a final message outcome. Rates divide by final messages, use whole basis points, and compare unrounded ratios to the supplied inclusive tolerances. A unique person may appear in several sequences. The maximum applies across them.

## Challenge the result

P1 appears three times across two sequences, exceeding the cap of two. The corrected source assigns the third message to its verified recipient. Final outcomes do not change.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-sequence-health/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
