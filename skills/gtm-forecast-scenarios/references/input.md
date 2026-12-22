# Forecast scenarios inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

`wins` contains booked deals from `start` through the review date, with their recorded dates. `deals` contains open deals and their current expected close dates. Open deals expected after `end` stay out. Overdue deals remain held. `history` has one row per different opportunity at snapshot time. Its `horizon` must be exactly as far away as `end` is from the current cut. Include every opportunity in that cohort, even when still open. Require comparable population rules and stage definitions. `open` has null result dates. Resolved outcomes require both dates. A known win after its own horizon is a miss for that horizon.

Only cohorts whose horizon passed by the cut contribute. With w known timely wins, k known outcomes and n mature trials, use w/k for the central scenario when k meets `minimum`. Missing observations contribute zero through one possible win each. Subtract `stress_bps` from w/n for downside and add it to (w+n-k)/n for upside. Clamp rates to 0 through 10,000 basis points. Round rates, then each deal in minor units, half away from zero. With insufficient support use a full zero-to-face range and no point. Dates use inclusive endpoints. Count only visible wins. An unavailable booked amount is excluded and flagged.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

The four booked deals contribute 140,000. P3 closes in January. The other four deals use three known outcomes per stage, including two timely proposal wins and one discovery win. Two mature outcomes are unknown and one cohort has yet to mature. Changing the evidence in the alternative is a distinct scenario, never a revision of the original cut.
