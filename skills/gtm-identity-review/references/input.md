# Account identity exceptions input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

- **records** uses `id` (stable ID), `source` (stable ID), `external` (stable ID), `master` (stable ID).
- **register** uses `id` (stable ID), `entity` (stable ID), `site` (stable ID).

Each source record has one proposed master. Proof must come from a separately obtained register keyed to the same source record. One operating site can have multiple source records. A master spanning sites or a site split across masters is held in full. A missing site proof makes the location of the conflict unknown.

## Challenge the result

A1 and A2 are separate sites under the same parent but share M1. Both are held. Moving A2 to its independently reviewed M2 clears the pair. A3 is unaffected throughout.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-identity-review/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
