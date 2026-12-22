# Specialist slot matching inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

One row per request and slot pair, up to eight requests with at most three options each. Revision must bind request, slot, economics and material service terms. Null prior_revision means no previous approval. No two prior routes can share a request or slot. Provide an independent register for the flexible book.

Enumerate all assignments including declining any request. Maximize integer contribution, then retained current reviews, then minimize selections needing review and break ties by sorted route IDs. For the greedy control take positive values in descending order with ID ties. Count all value ties before preferences. A forced cost compares the best legal assignment containing that route with the overall maximum. Prior cost is null when no prior exists or any prior review is stale or unavailable.

## Worked example

A2 offers a cent more than A1. Taking A2 leaves B1, losing $283.99 against A1 and B2 together. A2’s older approval cannot be assumed current. Correcting its revision makes the prior pair available, at the same $283.99 opportunity cost. C3 and D4 are independent in this standalone comparison.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
