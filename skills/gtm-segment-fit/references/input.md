# Account fit review input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `threshold` (positive integer), `max_age_days` (days).

- **accounts** uses `id` (stable ID), `excluded` (boolean).
- **criteria** uses `id` (stable ID), `weight` (positive integer), `required` (boolean).
- **signals** uses `id` (stable ID), `account` (stable ID), `criterion` (stable ID), `matches` (boolean or null), `observed` (ISO date).

Each account can have one value per criterion. A missing or expired observation contributes only to the upper bound. Explicit failures of mandatory criteria rule the account out. A mandatory unknown remains unresolved even when the weighted floor clears the threshold. Set the threshold in weight units.

## Challenge the result

A1 has seven confirmed points, but its required region is unknown. The repaired observation supplies that missing condition. A2 still misses the mandatory region despite its other attributes.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-segment-fit/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
