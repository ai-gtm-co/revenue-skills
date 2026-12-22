# Downstream schema impact inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Each row describes an existing contract. `missing` means removed. A new nullable field breaks a non-null guarantee. Narrowing nullability alone passes this reader check and still needs a writer review. Names use opaque dotted keys. Field IDs and output IDs are disjoint. Edges point from a field or output to a dependent output. Each output must be reachable from a field. Cycles and duplicate paths with identical endpoints are invalid.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

Four fields change. The board report depends on three intermediate views, so a type-only check misses the basis-point change and a row count overstates the number of consumers.
