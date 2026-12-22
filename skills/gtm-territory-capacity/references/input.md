# Territory workload and ramp input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

- **territories** uses `id` (stable ID).
- **seats** uses `id` (stable ID), `territory` (stable ID), `scheduled` (count), `ramp_bps` (basis points), `reserved` (count).
- **accounts** uses `id` (stable ID), `territory` (stable ID), `touches` (count), `minutes` (positive integer).

The territory ID defines the capacity pool. Each seat is assigned once. Usable minutes equal the floor of scheduled minutes times ramp_bps divided by 10,000, less reserved work, bounded below by zero. Demand is the sum of required touches times minutes per touch in the selected period.

## Challenge the result

East needs 300 minutes but starts with 200 usable minutes. West has unused time that cannot cover East automatically. Correcting the verified East ramp from 50% to 70% closes exactly 100 minutes.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-territory-capacity/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
