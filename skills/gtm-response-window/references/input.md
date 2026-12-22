# Clarification deadline map inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

A route is available strictly before its until minute. With integer minutes the last start equals until minus delay minus one. Use null if no nonnegative start fits. Check age at the start against max_age_min, inclusive. A check later than the proposed start is future evidence. Suppress comparisons on stale or future timing.

A fallback cliff arises when the standard route is open now but closes on or before the response. Expired is the count of cases with both routes closed at the response minute.

## Worked example

An answer takes two minutes. With the standard deadline at 12 the last safe start is 9. At 10 an immediate choice remains possible but a silent reply loses it. At 12 the premium deadline also closes on arrival.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
