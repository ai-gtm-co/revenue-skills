# Assignment handoff inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

`accounts` supplies the controlling owner and `credit_owner`. An explicit `cover` is valid through the inclusive `through` date. Unowned accounts may use temporary assignment. `requests` includes the proposed rep, separate credited rep, value and service window. `tasks` includes dates and status through the review day. Keep cancelled tasks for traceability. Each request is one distinct duty.

A completed task and an open task for the same request count as two actions. A missing date for closed work invalidates the input. Review by the current cut. This is a coverage snapshot, so use the original cut to investigate a past handoff.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

R5 may cover L1, but L1 has two tasks and credit moved away from R1. L7 lacks a covering agreement. The correction retains the cancellation record, keeps R5 on L1 with R1 credit and restores L7 to its named owner. C8 remains excluded.
