# CRM version as of a meeting inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use UTC minutes from midnight six days before as_of. Freeze the forecast at freeze_min. Replay through cut_min in the same seven-day window. deals maps each internal key to one opportunity. history contains immutable full versions with integer sequence, effective minute, first receipt, local currency, local amount, stage, probability in basis points and expected close. Select the latest effective minute at or before the business cut, then highest sequence. Receipt must also pass its own inclusive cutoff. Each opportunity and sequence pair must be unique.

## Worked example

A starts at EUR 100.00. A backdated revision effective at 590 arrives at 640, after the 600 freeze. It changes the corrected history to EUR 130.00. A subsequent revision effective at 700 belongs only in the later view.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
