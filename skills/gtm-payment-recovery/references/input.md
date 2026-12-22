# Payment recovery queue inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Use one invoice per row for a single period. `credit_minor` is the applied credit. Each attempt has one current state. Number attempts consecutively from 1 by invoice, including the original attempt. Dates cannot run backward. A partial settlement leaves a residual for reconciliation. A month without an attempt is separate from a decline. A covered invoice with an unknown attempt still requires a lookup.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

The unknown second attempt on C1 can still settle. C2 is past the five-day waiting interval after a soft decline. C3 stays disputed. In the second illustration the same attempt is confirmed, while the corrected charges still leave C1 with a $95 residual.
