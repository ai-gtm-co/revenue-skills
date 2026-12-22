# Partner registration and credit input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

- **deals** uses `id` (stable ID), `closed` (ISO date), `pool` (minor units).
- **registrations** uses `id` (stable ID), `deal` (stable ID), `partner` (stable ID), `start` (ISO date), `end` (ISO date), `approved` (boolean).
- **claims** uses `id` (stable ID), `deal` (stable ID), `partner` (stable ID), `share_bps` (basis points).

Each selected deal contains a partner-credit pool in minor units. Exactly one approved registration per claiming partner must include the close day. One positive split per partner is allowed and the shares must sum to 10,000 basis points. Largest-remainder rounding preserves the pool down to the last unit, with stable ID ties.

## Challenge the result

O1 has two valid registrations but claims sum to 110%. Its full 10,001 units stay unallocated. Correcting the second share to 40% produces 6,001 and 4,000 units. O2 is unaffected.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-partner-credit/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
