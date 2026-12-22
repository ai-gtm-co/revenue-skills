# Renewal price guardrails inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

Both tables use the renewal ID. The approval must cover the current cut and renewal date, including issued and excluding expires. A past renewal or withdrawn authorization is held. Cap the discount by rounding standard price times cap_bps down. Required net must be positive and at least the larger of the contract floor and service cost divided by one minus margin rate, rounded up.

Test the exact margin inequality without rounding percentages. Headroom can be negative on a current but excessive concession. A standard price already below the required net needs a separate resolution.

## Worked example

Standard recurring price is $2,000, service cost is $400 and the contractual floor is $1,650. A 15% cap allows at most $300. The $200 offer leaves $100 of room once R1 has evidence for phase P2.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
