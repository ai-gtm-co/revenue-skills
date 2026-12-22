# Reader and purpose check inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Each requests row names the exact grant key used. Supply all grants in the independent control. Use stable opaque reader and workspace IDs. active describes current workspace membership. verified describes the grant record. The from_day is inclusive, until is exclusive and revoked is inclusive when present.

minimum_days requires at least that many remaining calendar days, including today. Deny when any reader, workspace, work or purpose differs. Do not substitute another grant when a selected one fails.

## Worked example

A needs independent verification before it can pass. B has three days remaining. D was revoked on the cut and must remain denied even if the source and quotation checks pass.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
