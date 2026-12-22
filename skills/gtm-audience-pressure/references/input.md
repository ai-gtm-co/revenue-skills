# Cross-campaign contact pressure inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

Every campaign needs at least one membership. Each campaign-person pair occurs once. The permission on a membership covers only its specific campaign and channel at the cutoff. Require checked on or before the cut and valid_until later. Suppression, withdrawal or a breached individual cap blocks the entire fixed package. Do not shrink a package and keep its economic assumptions.

Count the union of known audience IDs for reach. Combined pressure sums proposed touches from all selected memberships plus historical use. The all-campaign stress count includes blocked packages. It is diagnostic and does not block every subcollection. Recheck current evidence before any subsequent use.

## Worked example

P1 occurs in A and D and has two remaining contacts. P3 occurs in B and C with just one left. The first pair fits together. The second does not. A also needs current evidence for P2 in the original edition.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
