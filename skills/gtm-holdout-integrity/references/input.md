# Experiment exposure audit inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

The assignment is the original label per person. Account identity supplies implicit links. `confirmed` is a final link adjudication. An unverified link needs upstream review. The window begins on `assigned` and ends immediately before day `horizon_days`. A complete feed through that point is required. Other campaign activity is `overlap` only if it can affect this endpoint. Count independent components wholly within an arm against `minimum_groups`. This is a support diagnostic, not a power calculation.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

Four people share a component via P3, P4, P5 and P6. One control received the target campaign, another has overlapping activity and P8 lacks follow-up. The alternate evidence disproves a shared key and reclassifies two event sources. All eight original labels remain intact.
