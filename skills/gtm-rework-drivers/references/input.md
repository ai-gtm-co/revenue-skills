# Rework by root cause inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

`expected_s` comes from the independent ticket ledger. The event key is unique within one ticket. Identical replays collapse. Conflicting bodies block the calculation. Hold the entire ticket for a missing duration, unconfirmed event or open duty. Zero-repair tickets belong in the denominator. A cause receives credit only for its own minutes. Cause ties sort by ID.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

Two exports repeat E3. Counting that repair twice would overstate the workload by a minute. After confirming E2 and closing J2, site corrections account for 135 of 210 seconds.
