# CRM sync replay input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `cursor` (count), `end_seq` (count).

- **snapshot** uses `id` (stable ID), `version` (positive integer), `deleted` (boolean), `fingerprint` (stable ID).
- **events** uses `id` (stable ID), `seq` (positive integer), `entity` (stable ID), `version` (positive integer), `op` (upsert / delete / restore), `fingerprint` (stable ID).

One input represents one ordered partition. A repeated position is harmless only when all semantic fields match. Each entity version advances by one. A tombstone can be reversed only by an explicit restore. The consumer must see every sequence through end_seq. An empty snapshot is valid for a new partition.

## Challenge the result

Two deliveries of sequence 41 describe the same deletion. The following ordinary update would resurrect the record. Only an independently sourced restore at version 3 makes sequence 42 admissible.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-sync-replay/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
