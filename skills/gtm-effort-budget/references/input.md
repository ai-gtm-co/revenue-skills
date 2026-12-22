# Cost of a complete review inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

One row per request at the common cutoff. Use disjoint activity seconds. `setup_s` covers the entire batch, including the share for unsuccessful arrivals. `hour_minor` is the loaded hourly rate. `pending` carries minutes observed so far. `missing` has a null wait. A closed refusal records a known disposition without implying service.

Round pooled labor once to the nearest minor unit. Compare the rounded total with the batch budget. Per-entry final cost is unavailable while any status is missing or pending.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

Six entrants include a refusal and one unserved request. J2 already waited 480 minutes. J4 lacks a disposition. The next version adds 60 seconds of active work across those two requests before the cost is considered final.
