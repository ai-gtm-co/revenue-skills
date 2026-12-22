# Campaign flight feasibility inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

One flight per campaign ID. Use local dates in one agreed business calendar. Begin at the later of first and as_of plus lead_days. Exclude until and any matching channel and market closure day. Each closure date counts once. Capacity equals eligible days times the daily cap. Divide spend by days and round up to see the smallest uniform daily ceiling. No available day means no daily figure.

This is a per-flight check. Multiple campaigns may still compete for the same total budget. Unlisted weekends are open. A flight longer than one year or a duplicate blackout requires a new export.

## Worked example

D has $400 left to place. The partner channel closes on December 2. The original exclusive end of December 3 leaves one open day at $250. Extending the end by a day makes a $200 daily ceiling sufficient.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
