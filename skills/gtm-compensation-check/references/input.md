# Commission statement review input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `base_bps` (basis points), `accelerated_bps` (basis points).

- **statements** uses `id` (stable ID), `quota` (minor units), `reported` (minor units).
- **credits** uses `id` (stable ID), `payee` (stable ID), `amount` (minor units), `reverses` (stable ID or null).

Use one statement per payee. Each reversal points to a credit for that same payee in this period. Reversals cannot exceed the original credit. Base and accelerated amounts share one final rounding to the nearest minor unit, with halves rounded up. Rates are marginal and supplied by the plan owner.

## Challenge the result

R1 has 150,000 units of net credit after a reversal. The first 100,000 pays at 5% and the remaining 50,000 at 10%. Paying the accelerated rate on the full amount overstates the statement by 5,000.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-compensation-check/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
