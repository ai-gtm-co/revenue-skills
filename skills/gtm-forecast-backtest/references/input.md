# Rolling forecast backtest inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

One row represents one series and origin. `end` must be exactly `horizon_days` later. `latest_input` includes the latest input to the estimate, bounds and baseline. `actual_minor` and `recorded` are either both known or both null. Dates after the review cut do not enter the score. `min_windows` is a policy minimum for review.

Positive bias indicates overforecast. WAPE is total absolute error divided by total actual. Skill is baseline absolute error less model absolute error, divided by baseline absolute error. A perfect baseline has no relative improvement denominator. Coverage counts actuals within inclusive lower and upper bounds. Pooled results weight absolute errors in a single currency.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

Only F1 and F2 are usable. F3 used a feature recorded a day after issuance and F4 had no available actual. On the usable pair model MAE is 6,000 against a 10,000 baseline. The corrected example represents separately recovered contemporaneous evidence.
