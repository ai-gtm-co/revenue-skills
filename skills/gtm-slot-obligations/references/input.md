# Booking obligation reconciliation inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

Supply one inventory row per slot and one entry per attempt. Use the latest evidence available at the review minute. Only released or failed with a matching revision clears an attempt. Confirmed remains bound. A held attempt before its exclusive deadline remains protected. Pending, expired or mismatched evidence blocks the slot and request. A calendar marked available despite a claim needs reconciliation. An unavailable slot without a claim stays closed.

Multiple active claims on one slot or one request invalidate the allocation. No retry or cancellation is attempted.

## Worked example

H1 has no matching receipt at minute 6. S3 appears free even though its hold expired at 5. The changed input supplies a release for rev1. H2 remains confirmed on S4 in both editions.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
