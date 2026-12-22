# Business-time service deadlines inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use integer UTC minutes from midnight six days before as_of. The seven-day window ends at minute 10080, exclusive. Keep one timezone and the same cut_min across the four reviews. The cases table supplies the submission, calendar ID and promised minutes per request. The shifts table contains nonoverlapping half-open UTC intervals for each calendar. Only calendars signed off in the case row can support a deadline. A deadline may fall at a closing boundary. Work exactly at the deadline has no remaining time. Extend the export when the supplied shifts cannot cover the promise.

## Worked example

A starts at 525 before opening. The 60 staffed minutes include 30 minutes before a 15-minute break, then 30 after. Its deadline is 615. There are 15 staffed minutes left at 600.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
