# Renewal forecast reconciliation inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

Review a single annualized cohort from the cutoff through the inclusive horizon. Require one forecast row per base renewal. Open requires null replacement, renewed requires a positive amount and churned requires zero. Future information, disagreements or an out-of-period record withhold both aggregate bounds.

Lower gross retention uses only the recognized lesser of replacement and starting revenue for closed rows. Upper adds the lesser of standard renewal and starting revenue for every open row. Ratios truncate to basis points. Count expansion separately. This is a scenario range conditional on the standard-price ceiling, without a probability assumption.

## Worked example

The four expiring balances sum to $8,000. R3 shows $1,980 against $2,000. The $20 difference suspends the range. After readback, all $8,000 is still open and the supported gross retention range runs from 0% through 100%.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
