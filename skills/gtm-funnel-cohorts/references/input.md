# Funnel conversion by entry cohort input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `horizon_days` (positive integer).

- **journeys** uses `id` (stable ID).
- **events** uses `id` (stable ID), `journey` (stable ID), `kind` (qualified / converted), `on` (ISO date).

Use one journey per prospect episode. Both endpoints count on the qualification day. Conversion at the exact end of the half-open window falls outside it. The rate counts distinct mature journeys with at least one conversion in the window. Duplicate event IDs invalidate the population.

## Challenge the result

J1 requalifies without becoming a second entrant. J2 initially converts before it qualifies. Repairing its conversion timestamp restores the mature rate. The newest journey is still accumulating follow-up.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-funnel-cohorts/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
