# Touchpoint eligibility at close inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use integer UTC minutes in the seven days ending on as_of. Minute zero is midnight six dates earlier. The example closes the report at 700 and reviews it at 950. Keep one reporting currency per packet. Scope each event ID to its producer source. conversions carries a neutral subject ID, conversion time and the evidence cutoff for the attribution decision. touches supplies the linked conversion ID, verified subject, campaign, occurrence, first knowledge and allowed measurement flag. Count the inclusive interval from conversion minus lookback_min to conversion. Only use receipts known by both evidence_min and cut_min.

## Worked example

B has a qualifying touch at 390 for a conversion at 510, exactly 120 minutes earlier. A later touch first received at 705 misses the 700 evidence cut. A 119-minute window drops B. F lacks permission for attribution.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
