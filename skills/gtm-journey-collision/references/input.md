# Cross-channel collision review inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Each person has one current local minute and a recent count taken before the whole wave. `permission` is specific to that step, channel and purpose. `off` always excludes it. A missing decision freezes other eligible steps for the same person. Eligible hours cover [start, end) within one day. Lower numeric priority wins. Select at most one optional step per person. A suppressed or delayed step is a resolved exclusion, distinct from a missing permission or conflicting priority.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

P1 has two eligible steps with equal priority. P2 is outside hours, P3 is blocked, P6 has already reached the three-touch cap and P7 lacks evidence. A verified opt-out for P7 and an agreed order for P1 resolve the two exceptions.
