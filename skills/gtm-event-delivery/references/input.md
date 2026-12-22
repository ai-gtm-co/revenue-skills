# Event delivery recovery inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Use one ordered partition with positions after `checkpoint`. Supply initial entity revisions and deletion markers in `prior`. New IDs begin at revision one. The stable `body` must identify exactly one immutable payload. Bind that reference upstream. Never reuse a delivery key across checkpoint windows. This rehearsal deduplicates within the supplied window. Retain the durable key registry across restarts in a production design.

`evidence` has one result per key and integer second. Times use the same origin as `now`. A busy result delays the next attempt by the larger of `retry_after` and `delay` times two to the power of attempts minus one. A timeout requires observed or absent before any retry. Absence restarts the delay at lookup time. Only transport attempts count toward `limit`. Entries after `now` cannot clear a hold. Interleaving across keys is possible, but only a contiguous prefix advances. Reconcile tail receipts before resuming. The prior scope and stream order must come from an independent export.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

Offsets 41 and 42 have one logical change. K2 waits three seconds after a busy response. The unknown result at 44 holds the checkpoint at 43. A matching observation for K8 and acknowledgements through K6 advance it to 48 without submitting K8 again.
