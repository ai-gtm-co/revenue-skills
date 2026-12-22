# CRM migration planner inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

`accounts` contains one row per source account. `targets` is the full relevant destination population with positive integer revisions. `links.id` is the source ID, `target` the reviewed destination ID and `version` the expected destination revision. Zero means the destination must be absent. A case-only target alias or repeated external key blocks the affected records. `owners` declares one active area per owner.

Map external fields before running. `amount_minor` is the single account exposure. `updated` is the business revision date. Set `max_age_days` to the agreed freshness limit. Newer targets and different same-day images require another review. Existing external key spelling survives. The stricter permission wins in order deny, unknown, allow. A create has no prior image. A null restore means the staged creation would need to be removed in a separate controlled operation. Revisions here model a sandbox increasing by one. Never assume a provider shares that behavior.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

A1 changes from 55,000 to 60,000. C8 keeps its denial although A8 says allow. A4 and A5 share one external key after case folding. The link to C6 expects revision 5 but the export shows 6. The correction fixes the owner, external identity and stale link while retaining the restriction.
