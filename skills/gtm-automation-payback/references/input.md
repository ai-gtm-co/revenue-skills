# Automation break-even inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

One row per disjoint lane. `after_s` excludes `repair_s`. Both include only recurring labor, with the build separately counted in `setup_minor`. The same hourly cost applies to all lanes. Credit a fraction `realization_bps` of time saved, charge 100% of overruns, then subtract incremental per-entry cost. Reduce each lane to a whole downside volume by flooring. Round only the portfolio totals. Payback uses the exact monthly net before display rounding. An unknown follow-up withholds both projections.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

Standard work gets faster, but the original exception path needs 40 more seconds than its baseline and has no verified follow-up. The corrected case verifies a shorter repair. Compare downside payback to the twelve-month window.
