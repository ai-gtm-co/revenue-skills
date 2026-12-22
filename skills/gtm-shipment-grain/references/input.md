# Shipments and service obligations inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Minutes are UTC offsets from midnight six dates before as_of. Close the operating window just before close_min. Use only receipts known by cut_min, inclusive. lanes names unique hubs. jobs assigns each order to one lane with a positive promised quantity in a common physical unit. allocations has one row per shipment and job. All parts of a shipment must agree on lane, dispatch time and first receipt. Allocate shared shipments explicitly. More delivered than promised requires investigation. fill_bps is the unit fill rate, truncated to full basis points.

## Worked example

A dispatches two shipments of one unit each against one job for two units. Both count as shipments and exactly one job is complete. B packs two obligations into a single dispatch. One other job on each lane remains open.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
