# Customer proof permissions inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Each proposals row covers one advocate ID, story, edition, channel, market, audience, use date and named grant. Use opaque keys. The grants table is an independent register. Match the entire scope, including the advocate. The start is inclusive. The expiry and withdrawal day are excluded. A proposed date cannot be in the past.

The buffer_days policy requires the right to remain valid through the stated number of days after use. A confirmed no is final for this review. If the grant cannot be verified, hold the proposal.

## Worked example

A has a matching private call grant after verification. D has withdrawn. E permits a case study only. Neither D nor E should be assigned to any reference call.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
