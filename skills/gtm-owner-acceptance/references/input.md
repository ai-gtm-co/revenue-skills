# Owner acceptance history inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use integer UTC minutes from midnight six days before as_of. The seven-day window ends at minute 10080, exclusive. Keep one timezone and the same cut_min across the four reviews. accounts gives the baseline owner for each request and site. Every offers row has an origin, target, offered minute, optional acceptance time and optional knowledge time for the acceptance. Leave both acceptance fields blank for an open offer. Only a verified receipt visible by the cut can move ownership. Offers are visible at their recorded offer time.

## Worked example

A stays with North while the offer to South is open. B was accepted by South at 580, but the receipt only reaches operations at 605. C moves at 590 after the receipt is verified.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
