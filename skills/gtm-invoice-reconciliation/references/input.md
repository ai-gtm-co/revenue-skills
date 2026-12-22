# Billing schedule reconciliation input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

- **schedule** uses `id` (stable ID), `account` (stable ID), `due` (ISO date), `amount` (minor units).
- **postings** uses `id` (stable ID), `schedule` (stable ID), `account` (stable ID), `issued` (ISO date), `kind` (invoice / credit), `invoice` (stable ID or null), `amount` (minor units).

Use positive posting amounts with a separate invoice or credit type. Future schedules have zero due now. A credit must point to an earlier or same-day invoice on the same schedule and cannot exceed its remaining balance. Cross-account postings invalidate the comparison.

## Challenge the result

S1 is underbilled by 500 units and S2 is overbilled by 500. The net gap is zero, but 1,000 units need review. The repaired invoice and credit match their respective schedules.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-invoice-reconciliation/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
