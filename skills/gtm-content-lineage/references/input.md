# Derivative content impact inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use roots for the approved claim revisions. Each uses row identifies an asset, its claim and an optional immediate parent asset. A null parent is a direct derivative of the claim. Every linked asset must be present, and at least one asset must use each claim.

Use one parent per derivative in this model. Split multi-claim assets into distinct claim placements before review. Cycles, unknown parents and cross-claim links block the whole analysis.

## Worked example

The email e-es carries r2, yet its parent a-es originally used r1. That places two live assets at risk. Correct the parent and recheck the child’s content before accepting its current label.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
