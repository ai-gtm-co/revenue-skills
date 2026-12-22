# Clarification permission at use and reply inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

One checks row and one grant assessment share each case ID. Require matching subject, purpose and channel and verified evidence. Allow only the interval from from_min inclusive to until_min exclusive. A supplied withdrawal takes effect at that exact minute. A positive reply right also requires an original right. The two moments are independent checks of a supplied scenario.

Deny, expiry and known withdrawal are supported stops. Unknown evidence or a mismatch closes both paths and requires investigation. Use a current authoritative source at real decision time. Never resolve missing evidence by silently assuming consent.

## Worked example

QX starts at minute 6 and its right ends on withdrawal at minute 8. The first comparison is allowed in this model. The reply cannot be considered. QN remains denied through both editions. Q6 needs proof verification.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
