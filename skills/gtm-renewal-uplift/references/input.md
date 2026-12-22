# Renewal offer economics inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

Assume zero contribution on churn and service cost only for a renewed contract. Use integer basis points. Subtract service cost from standardized annual revenue, then subtract the recurring concession in each offer scenario. Round each expected contribution to the nearest minor unit, halves away from zero, before differencing.

The exact strict threshold in whole basis points is floor of baseline margin times base_bps divided by discounted margin, plus one. Report null when even 100% cannot strictly improve the unrounded comparison. Evidence must include the cut and exclude its expiry. Nonpositive offer margin or expired evidence withholds the comparison.

## Worked example

At $1,600 baseline margin with 50% renewal, expected contribution is $800. A $200 concession leaves $1,400 margin. The first strictly better whole-basis-point rate is 57.15%. R1 yields a $530 gain in A and a $100 loss in B. The $100 baseline discount cost matters even with no change in renewal rate.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
