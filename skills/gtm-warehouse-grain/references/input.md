# Warehouse grain audit inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

`facts.id` identifies an immutable booking. `account` is the natural account key. `effective` is the business event date and `recorded` is when the fact became known. `versions.id` is a unique version key. Validity starts at `valid_from` inclusive and ends at `valid_to` exclusive. Null means unbounded. Only versions recorded by the cut can match.

Use one snapshot of version history as known at the cut. Preserve that snapshot when a correction arrives. A later correction that overwrites a previous row cannot be reconstructed from the new row alone. This audit checks coverage at actual fact dates. Audit intervals without transactions separately before loading the full dimension.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

On November 8 two versions match O1. On November 12 no version covers O2. The naive join inflates the total by only 10,000, hiding 60,000 duplicated and 50,000 omitted. Making the first interval end on the 8th and the West interval start on the 12th restores all four bookings.
