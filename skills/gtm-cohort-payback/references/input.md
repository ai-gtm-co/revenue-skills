# Acquisition payback cohorts inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

One row per cohort age from 1 to `closed_months` including empty periods. The declared closed age is as of the review cut. Require complete cash and servicing cost evidence for every included month. `acquisition_minor` is the total upfront outlay for the cohort. Reported common-age totals cover only fully reconciled cohorts at least that old. Report the original entrants excluded. Never annualize short histories.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

October covers $100 in month one, falls to $80 after net refunds in month two and returns to $120 in month three. November's second month cannot be used until it is complete. At equal age both cohorts are below payback.
