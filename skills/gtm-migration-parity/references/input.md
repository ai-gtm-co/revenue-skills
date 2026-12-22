# Migration readback inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Use `planned` for the full in-scope expected destination after staging, including retained rows, and `readback` for the same scope observed independently. List expected keys for both cuts separately. Each row carries target ID, external key, area, owner, segment, business revision date, permission, account amount and exact destination version. Preserve null attributes. Compare all fields exactly. No tolerance or exchange rate is implied.

Net difference is observed minus planned. Gross difference sums absolute changes, with an absent side contributing zero only for this calculation. A permission moving from deny to unknown or allow, or unknown to allow, is treated as a separate escalation. A missing or extra ID always stays visible.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

C1 is short 10,000 minor units and C2 is over by the same amount. Net drift is zero, gross drift is 20,000. C8 has a more permissive value than the plan. Restoring all three after-images removes the exceptions.
