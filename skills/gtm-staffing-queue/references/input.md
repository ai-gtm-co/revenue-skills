# Shift coverage simulator inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

The clock starts at zero and spans at most a week. Shifts are half-open. Overlap for the same agent invalidates the rota, even across lanes. A job cannot straddle two windows. Consider arrivals and the next free agents in clock order. At a tie, take the highest-priority waiting job that fits any free shift, then earliest due, earliest arrival, ID. Priority 1 is highest. Prefer the earliest ending window, then agent and shift ID. No work is preempted. Finish at the due minute is on time.

This deterministic dispatch rule is a scenario, not an optimality certificate. Unplaced work has no invented wait.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

J2 arrives after J3 but has higher priority. The original desk shift ends before J3 fits. A short verification slot cannot take J6. The alternate rota covers all six jobs with the same two agents.
