# Forecast hindsight review inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use UTC minutes from midnight six days before as_of. Freeze the forecast at freeze_min. Replay through cut_min in the same seven-day window. reports includes the meeting version, forecast version actually used, first availability of that cited version, the reconstructed gross amount and the published gross amount in reporting minor units. Calculate published minus reconstructed. A source later than the meeting or a mismatched version is always disputed. Monetary tolerance is inclusive. The linked review rechecks the versions against CRM history and recomputes the translated amount.

## Worked example

A cites AA, a revision learned forty minutes after close. Even if its value matched, the citation would need review. C and D each differ by 20 cents with opposite signs. Their signed sum is zero but the gross discrepancy is 40.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
