# Revenue data readiness input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `cut_minute` (UTC minute).

- **nodes** uses `id` (stable ID), `watermark` (UTC minute), `loaded` (UTC minute), `max_age` (positive integer), `expected` (count), `actual` (count).
- **edges** uses `id` (stable ID), `upstream` (stable ID), `downstream` (stable ID).

Minute offsets are UTC minutes from a single declared origin. Each node has a business watermark, a completed load, a maximum data age and two control counts. A downstream load before its dependency is stale even if its own watermark passes. Use directed upstream-to-downstream edges. Cycles and dangling edges invalidate the graph.

## Challenge the result

A recent CRM load contains 200-minute-old data. It blocks the revenue dashboard despite balanced row counts. A verified watermark of 980 at a 1,000-minute cut clears both nodes. The independent billing source remains available.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-data-freshness/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
