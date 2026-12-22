# Enrichment budget planner inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

The unit is one account and one field. `accounts` contains the priority, eligibility for enrichment and the last verified date or null. Higher priority is served first with ID ties. Each provider has a distinct positive rank per plan and a fixed integer cost per attempt. Each `results` row describes one known account-provider pair. Ambiguous results stop the account for stewardship. Use one historical snapshot no older than `fresh_days`.

The budget is shared across accounts and starts fresh in each plan. Stop the current account if the next provider does not fit. Reserve no imagined credit for a missing outcome. If evidence is missing for a required attempt, the whole comparison is unavailable. The `blocked` field names the provider skipped for lack of budget and the credit shortfall at that step. Use the two rank summaries to see attempts, verified hits, blocked steps and credits at each position in each order. Map the rank back to the provider in that plan before comparing costs. The gained and lost counts show changes in which accounts are newly verified, even when both totals match. Provider deltas are descriptive, conditional on these recorded outcomes.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

With six credits, the original order reaches C1 and C2. Trying the alternate first spends only one credit on C1 but adds a miss on C2. The third eligible account is still uncovered. Raising the budget to nine lets both paths reach all three. C3 stays excluded and C4 already has current evidence.
