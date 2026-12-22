# Exchange rates at forecast close inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use UTC minutes from midnight six days before as_of. Freeze the forecast at freeze_min. Replay through cut_min in the same seven-day window. The packet currency is the reporting currency. lines records local source amounts and their CRM version. rates groups observations by source currency, with numerator reporting minor units per denominator source minor units. Include minor-unit scale in this ratio. Use one signed-off rate book and target currency throughout. A quote expires at age ttl_min. Round each converted amount half up to one reporting minor unit before weighting.

## Worked example

A rate of 11 reporting cents per 10 EUR cents values A at 11,000 reporting cents. The observation at 595 arrives at 620 and cannot replace the rate known by 600. The CAD rate is exactly 80 minutes old at the freeze.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
