# Receivables and unapplied cash input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

- **invoices** uses `id` (stable ID), `account` (stable ID), `issued` (ISO date), `due` (ISO date), `amount` (minor units), `disputed` (boolean).
- **receipts** uses `id` (stable ID), `account` (stable ID), `received` (ISO date), `amount` (minor units).
- **allocations** uses `id` (stable ID), `invoice` (stable ID), `receipt` (stable ID), `amount` (minor units).

Use posted, collectible invoice amounts net of documented credits and cash receipts through as_of. Payments may settle several invoices and vice versa. An allocation cannot exceed the receipt or the invoice. Cross-account allocations and unknown keys stop the whole review. A dispute applies only to the remaining balance.

## Challenge the result

A partial receipt leaves 1,000 units unallocated and 1,000 disputed on the same account. The corrected allocation clears both. The older, undisputed invoice remains in the 31–60 day bucket.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-collections-aging/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
