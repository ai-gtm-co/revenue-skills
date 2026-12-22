# Backfill window planner inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Each ID has a distinct target. `verified` means an independent readback of the intended after-image at the declared revision. A verified descendant needs verified ancestors. `new` means no attempt. `unknown` retains the original attempt. Choose the smallest priority then ID among topologically available tasks. A blocked job consumes no time or credits. Complete-plan shortfalls count each non-verified job once and remain unavailable until receipt and revision questions are resolved.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

B2 has an unknown receipt and a changed revision. Its two descendants wait. In a new review, after confirming no prior effect and rebasing, 22 minutes and 3,950 credits fit all four remaining tasks. B5 needs no replay.
