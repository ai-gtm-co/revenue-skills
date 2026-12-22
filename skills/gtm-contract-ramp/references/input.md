# Contract ramp and proration inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

All ranges include the start date and exclude the end. Supply only rate revisions relevant to this period. An overlapping proposal without approval prevents pricing for the affected subscription. `period_minor` is the full-period charge. Use the actual number of days in the selected period as the divisor. A positive delta means billed above the reconstructed amount. Withhold portfolio totals if any rate schedule is incomplete.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

C1 upgrades halfway through the month, so $300 and $600 rates produce $450. C3 starts with twenty of thirty days remaining and owes $50. Opposite $50 errors on C1 and C2 net to zero.
