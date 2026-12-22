# Conversion event deduplication inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use integer UTC minutes in the seven days ending on as_of. Minute zero is midnight six dates earlier. The example closes the report at 700 and reviews it at 950. Keep one reporting currency per packet. Scope each event ID to its producer source. orders declares one expected source, event, order, occurrence minute and original value per conversion. callbacks carries the original payload and its first ingestion minute for each delivery. Repeated source and event pairs are allowed only in callbacks. A conversion with no delivery at this cut is unseen. A later retry cannot move the original receipt.

## Worked example

Two copies of web event eA describe order OA. One store event also uses eA for OC. A mismatched retry on OA blocks A until the original amount is reconciled. OC remains a separate conversion.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
