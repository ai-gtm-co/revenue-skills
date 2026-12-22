# Lifecycle journey simulator inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Use one row per current optional enrollment. Global `blocked` must be consistent for all rows for the same individual. `subscription` is specific to that enrollment and channel. A withdrawal on that journey remains effective throughout the supplied history. A confirmed resubscription requires a separately reviewed history. Any goal on or after entry ends the step. Include the complete relevant communication history across all campaigns in `events`. Outside campaign contacts count toward pressure.

`wait_days` starts at the entry date. Use a rolling window including the review date. Smaller `priority` wins conflicts, then earlier due date and stable entry ID. Review competing steps together. Events recorded after the cut cannot change the historical decision. This is a single-step rehearsal and assumes the step has not already executed.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

J1 already activated. J2 withdrew and J3 is globally blocked. J4 has not reached the three-day wait. J5 has no verified subscription and the correction marks it off. J6 was contacted yesterday by another campaign. J7 has a goal that was still unknown at the cut.
