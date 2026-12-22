# Routing and territory simulator inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Use one local service date for the entire file. All times are integer minutes after midnight in the same business clock. `minute` is the planning instant. Each lead has already arrived, and `due` is the latest permitted start. There is at most one open lead per account. Value measures covered exposure, never predicted revenue. `named` is a hard rep restriction or null.

Each roster gives rep ID, opening, closing, minutes per response, slot budget and already reserved slots. Slots start at the later of opening or now. Reserve the earliest slots first. A response must finish by closing. Each coverage rule enables one area and segment in either plan. A named rep must also cover that territory.

Priority descends first, then earlier deadline, higher exposure, earlier arrival and lexical lead ID. A maximum-cardinality matching preserves each feasible higher-ranked lead. Try free slots in time and rep order before moving earlier assignments. This objective values service under priority rules. It makes no promise about minimum wait, fairness or maximum value.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

R5 can serve the high-priority East lead L1, freeing R1 for the named L7. R4 starts earlier for L6. The proposal also removes South from R3, stranding L5. Restoring that single coverage rule brings five eligible leads into the plan while all three restrictions remain in effect.
