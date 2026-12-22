# Buying signal review inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

`rules` map a signal type to points, direction and half-life in days. Each whole half-life halves its contribution with integer truncation. After `max_age` days a signal contributes nothing. `signals` require stable account, original source group, rule, observation date and recording date. Reject impossible chronology and exclude evidence first recorded after the cut.

Take the strongest positive and strongest negative separately per case-insensitive origin. Break ties by the lowest observation ID. Sum signed contributions and require both `minimum_points` and `minimum_origins` positive independent origins. For the stress case remove the origin with the largest positive net contribution. The stress result is diagnostic.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

F1 and F2 are two copies from the same company. C1 gets 40 points once and 30 from an older project signal. C2 loses 20 points for contrary evidence and has one late record. Adding a separate current buyer observation changes its research status.
