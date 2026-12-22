# Research source refresh inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Each reads row is a second observation of a named source for one investigation. Supply the earlier and current content identifiers and rule names. An unchanged response must have the old identifier. A missing or failed read has no new body. Each prior date is an earlier successful observation. At the age limit a new check is due. No missing or expired row can contribute active support. Supply the exact site key that owns the source. The linked review checks it against both the account directory and report register.

## Worked example

The initial lookup for A timed out. A later confirmation of body V1 under a changed parser calls for reprocessing, even though no replacement content was transferred. B carries new content.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
