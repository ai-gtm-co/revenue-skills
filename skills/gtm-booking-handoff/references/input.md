# Signed order handoff input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

- **deals** uses `id` (stable ID), `account` (stable ID), `revision` (stable ID), `amount` (minor units).
- **orders** uses `id` (stable ID), `deal` (stable ID), `account` (stable ID), `revision` (stable ID), `signed` (ISO date or null), `start` (ISO date), `owner` (stable ID or null).
- **lines** uses `id` (stable ID), `order` (stable ID), `amount` (minor units).

Each deal expects one current signed order. Historical orders can remain in the input. An order must have at least one line, an implementation owner and a signed date no later than the cut or service start. The net sum of its lines must match the won amount exactly.

## Challenge the result

O1 is short 500 units even though it has an owner. The corrected order line closes the difference. The already matched O2 remains visible on both runs.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-booking-handoff/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
