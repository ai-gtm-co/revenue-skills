# Campaign holdout analysis inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Use stable randomization-unit IDs. Each `arm` is its initial assignment. `crossed` flags allocation violations. `converted` is a finalized binary outcome for the chosen horizon. Leave both outcome and `recorded` null while unobserved. The recording date must be at or after horizon completion. Future labels remain unknown. The split is treatment's share of all assignments.

`planned_bps` and `tolerance_bps` define an inclusive acceptable allocation range. `min_per_arm` is an operator floor. Bounds use all assigned denominators. Place unknown holdout outcomes among successes and unknown treatment outcomes among failures for the lower endpoint. Reverse for the upper endpoint. Round endpoints outwards in basis points. The optional point truncates toward zero.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

Six assignments per group produced three known treatment conversions and two holdout conversions. One treatment outcome is missing. One subject crossed over. The observed-population difference spans 1,666 through 3,334 basis points. The corrected example resolves the label and the disputed exposure evidence.
