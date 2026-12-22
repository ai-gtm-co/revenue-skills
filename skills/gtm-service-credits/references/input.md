# Service credit review inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Intervals include the first minute and exclude the end. All times are integer offsets from a common origin and must fall inside `period_min`. Only include confirmed relevant events within each subscription's delivered service. The highest reached threshold applies once to its base, rounded to the nearest minor unit. A complete empty feed is zero downtime. A partial feed has unknown credit. Totals are withheld when any feed is partial.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

C1 has 170 reported outage minutes but only 110 distinct minutes. Fifteen overlap an approved maintenance window. The 95 qualifying minutes earn a modeled 10% credit of $45, half of the original statement amount.
