# Closed-period adjustment review inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use integer UTC minutes in the seven days ending on as_of. Minute zero is midnight six dates earlier. The example closes the report at 700 and reviews it at 950. Keep one reporting currency per packet. Scope each event ID to its producer source. reports supplies the frozen version, freeze time, frozen value and count, revised value and count and independent agreement flag. Zero count requires zero amount. An active event may legitimately have a value of zero. The review horizon runs from freeze_min and includes its final minute. At the exact materiality floor a nonzero change enters review.

## Worked example

A changes by −1,500 after its first replacement. C changes by +200 and stays below a 500-unit threshold. E adds a conversion after close. Neither small changes nor expired changes can silently disappear.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
