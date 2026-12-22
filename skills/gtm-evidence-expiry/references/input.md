# Commercial evidence expiry inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

`claims` records account, revision, accountable role and required count of independent origins. Each `evidence` row links to one claim. Use `origin` for the original authority rather than the publication carrying a quotation. Origin comparison ignores case. Dates must keep observation before or on both recording and validity end.

Only observations recorded by the cut for the requested revision participate. Within an origin use the most recent observation date. Same-day contradictions require resolution. Expiry is inclusive. Withdrawals supersede earlier evidence and do not count as independent support. A different active dispute remains a hold even after quorum is met.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

K1 has two product records but a single active origin. Field proof expired yesterday. K2 still has an audit dispute because the next supporting note was recorded after the cut. The alternative supplies a fresh field observation and a separate superseding audit record.
