# Holdout contribution bounds inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

One finalized outcome per assigned person at the common horizon. All three amounts and `final_day` are present together or all null. A future record is unknown at the cut. Refunds cannot exceed gross. Each person's net outcome must lie between negative `max_loss_minor` and positive `max_gain_minor`. Fixed `spend_minor` is the incremental cost of the campaign across the whole treatment arm. Bound unknown assignments in opposite directions. Round limits outward in minor units.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

The observed treatment contribution is $330 and known control contribution is $160. A control result is missing. After $80 spend the descriptive contrast spans a loss of $110 to a gain of $130. Recording P8 at $45 narrows it to $45 before statistical uncertainty.
