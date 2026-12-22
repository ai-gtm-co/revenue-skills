# Forecast period inclusion inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use UTC minutes from midnight six days before as_of. Freeze the forecast at freeze_min. Replay through cut_min in the same seven-day window. calendar supplies a single inclusive start and exclusive end date. lines are frozen version IDs with stage, close date, approval and probability in basis points. Won requires 10,000 bps and lost requires zero. A qualifying open line at the inclusive confidence floor is weighted at its stated probability.

## Worked example

D is open at 4,000 bps and falls below the 5,000 floor. E is won and kept separate. C at 6,000 belongs to December. Moving the threshold to 6,001 drops C without touching its CRM record.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
