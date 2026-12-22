# Renewal notice calendar input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `lookahead_days` (days).

- **contracts** uses `id` (stable ID), `revision` (stable ID), `owner` (stable ID or null), `recurring` (minor units).
- **terms** uses `id` (stable ID), `contract` (stable ID), `revision` (stable ID), `effective` (ISO date), `term_end` (ISO date), `notice_days` (days), `convention` (calendar / other).

The current revision on the master must match exactly one effective term. The supplied convention subtracts whole calendar days from the inclusive term_end. A deadline today has zero days remaining. A missing owner, unknown revision or unreviewed convention prevents a dated recommendation.

## Challenge the result

K1 has 31 days of notice on a December 31 term, making the review due today. K2 names a revision missing from its supplied schedule. The repaired evidence restores the correct revision and keeps the older dates out of the queue.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-renewal-calendar/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
