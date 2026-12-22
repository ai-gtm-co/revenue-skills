# Creative and destination clearance inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

Placements reference an approval ID. A missing approval, mismatched subject, withdrawal, future issue or insufficient coverage holds that placement. Compare issued on or before the cutoff and first day. Expiry must reach the exclusive flight end and remain later than the cutoff. A placement ending exactly at the approval expiry is covered. Use the earliest proposed start and latest possible end if several shorter flights are under review.

Use opaque page IDs and revision IDs. The check does not open links or verify authorship of the register.

## Worked example

B retains its approved roundtable creative but the destination changed from r1 to r2. A corrected register with evidence for r2 clears the mismatch. An extended flight still needs term coverage.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
