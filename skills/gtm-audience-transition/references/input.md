# Audience change review inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

One complete row per original candidate. `previous` is the last reviewed list and `synced` the current destination. `previous_exit` is the most recent prior removal date. The cooldown applies only outside the previous list. A pro account qualifies at or above `min_fit` when its activity age is less than `active_days` calendar days. The re-entry interval expires on the boundary. No activity date means unknown. Every known date must be on or before the cutoff.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

P3 remains on the destination despite a block. P4 is stale. P5 qualifies but is missing. P8 exited only three days ago. The corrected extract resolves drift and the unknown score for P2 while retaining the block.
