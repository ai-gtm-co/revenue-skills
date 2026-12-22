# Late revenue restatement inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Use a consecutive span of business dates no later than `closed_on`. Each event has a producer-scoped immutable key, a business date and a recording date. Repeated bodies count once on first receipt. A conflicting body needs a distinct correction event. Future receipts do not affect either total. The rolling refresh includes the cutoff and the prior `lookback_days` minus one days. Gross gaps are absolute per day and kind.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

A late $100 sale and a late $100 refund fall on different dates. The net change is zero. Both dates are beyond the seven-day refresh. The alternate load fixes both while leaving the original close and replayed receipt intact.
