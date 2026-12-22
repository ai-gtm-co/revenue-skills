# Presales contribution by route inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

Use one row per request and slot pair. The price applies from quoted_on through the day before valid_until. Multiply combined prep and delivery minutes by the hourly rate, divide by 60 and round once to the nearest minor unit, halves up. Subtract this labor and travel from gross. Missing current proof withholds the net value. Zero or negative contribution requires review.

The highest supported positive row is a single-route comparison only. Preparation cost is financial here. The separate service window must already allow for any off-calendar work.

## Worked example

C3 costs $90 for one combined hour plus $10 travel against $400 before these costs. Its price expires on the cutoff date. A confirmed extension restores the $300 comparison.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
