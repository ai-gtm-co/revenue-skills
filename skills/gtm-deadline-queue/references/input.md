# Response review scheduling inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use integer UTC minutes from midnight six days before as_of. The seven-day window ends at minute 10080, exclusive. Keep one timezone and the same cut_min across the four reviews. jobs identifies a site, expected owner, remaining SLA work minutes, effort, points and suppression state. Everyone shares one service calendar and one internal reviewer. budget_min is available working time from now. No new tasks arrive during the plan. Choose maximum points, then most jobs, least effort and deterministic ID order under earliest deadline ordering. Equal completion and remaining time is feasible.

## Worked example

In the linked review after excluding unseen F, at 600, B needs seven minutes and has seven left. C needs five and has twelve. A alone would use twelve for eleven points. B and C together fit and yield fourteen. Suppressed E stays out even with 100 points.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
