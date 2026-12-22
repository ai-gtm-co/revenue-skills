# Acquisition cost by cohort input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `horizon_days` (positive integer).

- **cohorts** uses `id` (stable ID), `channel` (stable ID), `start` (ISO date), `spend` (minor units).
- **wins** uses `id` (stable ID), `cohort` (stable ID), `won` (ISO date).

A cohort has one row per channel and start date. Wins use unique account IDs and an explicit cohort key. The observation window includes the start and ends just before start plus horizon_days. A cohort becomes mature on that end date. Costs are rounded to the nearest minor unit, half up.

## Challenge the result

The October cohort has one customer for 20,000 units. November spend remains immature. The corrected export uses the documented earlier start and the same 30-day follow-up for both cohorts.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-spend-efficiency/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
