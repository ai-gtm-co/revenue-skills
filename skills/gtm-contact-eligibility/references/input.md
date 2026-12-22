# Contact preference review input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

- **requests** uses `id` (stable ID), `person` (stable ID), `channel` (email / phone / sms), `purpose` (stable ID).
- **permissions** uses `id` (stable ID), `person` (stable ID), `channel` (email / phone / sms), `purpose` (stable ID), `decision` (grant / deny), `start` (ISO date), `end` (ISO date).
- **blocks** uses `id` (stable ID), `person` (stable ID), `channel` (all / email / phone / sms), `start` (ISO date), `end` (ISO date or null).

Each permission is effective from start through end inclusive. The latest scoped decision controls, with a denial winning a same-day tie. An expired newer record cannot revive an older grant. An active suppression wins regardless of a grant. Use all for a block across channels. Historical entries must start no later than as_of.

## Challenge the result

Both requests have an email grant. A global block on P2 still controls. The repaired input has independent evidence that the block ended before the cut. Never move an expiry just to get a clear result.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-contact-eligibility/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
