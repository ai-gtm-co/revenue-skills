# Quote margin and approval review input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `max_discount_bps` (basis points), `min_margin_bps` (basis points).

- **quotes** uses `id` (stable ID), `revision` (stable ID), `valid_through` (ISO date).
- **lines** uses `id` (stable ID), `quote` (stable ID), `list` (minor units), `net` (minor units), `cost` (minor units).
- **approvals** uses `id` (stable ID), `quote` (stable ID), `revision` (stable ID), `exception` (discount / margin), `issued` (ISO date), `through` (ISO date).

The example uses total extended line values for one currency. Compare rates by integer cross multiplication, before display rounding. Zero list or net value requires manual review. An approval covers only its matching revision, exception and inclusive date range. Never count an expired quote as reviewable.

## Challenge the result

Q1 gives a 25% concession and falls below the 40% margin floor. The existing discount approval covers the right revision. The margin approval points to an older revision. The repair supplies the verified current approval.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-deal-desk/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
