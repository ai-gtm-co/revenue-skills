# Retention portfolio stress test inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

One option per renewal. Up to twelve rows. All contribution figures are after service cost and include any discount already. Use the concession amount only as a budget constraint. Exclude unconfirmed rows. Enumerate every subset within budget and review slots, including making no offer. Sum differences from base in each scenario before taking the lower value.

Rank by the lower sum, then the weighted sum for a downside policy. Reverse those priorities for a mean policy. Prefer lower spend, then fewer offers, then sorted IDs. Compare integer weighted numerators before rounding. Report the difference of means rounded once. An empty set has zero incremental contribution.

## Worked example

R1 gains $530 in one state and loses $100 in the other. R2 reverses those two changes. R1 and R2 together gain $430 in either state. The higher weighted choice R1 and R3 gains $552.50 on average but only $80 in the weaker state. Protecting the downside costs $122.50 of modeled mean.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
