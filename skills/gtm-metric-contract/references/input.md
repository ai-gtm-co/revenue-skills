# Metric definition bridge input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `material_bps` (basis points).

- **observations** uses `id` (stable ID), `period` (prior / current), `unit` (stable ID), `old_in` (boolean), `old_win` (boolean), `new_in` (boolean), `new_win` (boolean).

Each observation marks whether a reporting unit was in scope and successful under both rules. A success outside its denominator is invalid. Rates use whole basis points. Differences and reconciliation are computed on those displayed rates. A material definition effect is held for owner review even when the arithmetic closes.

## Challenge the result

The old rate stays at one half in both periods. The new rule excludes the previous miss and also excludes the current miss. The headline rises by 5,000 basis points with zero movement at a fixed definition. Restoring the common approved eligibility removes the apparent gain.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-metric-contract/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
