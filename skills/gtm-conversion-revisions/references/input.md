# Conversion revision ledger inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use integer UTC minutes in the seven days ending on as_of. Minute zero is midnight six dates earlier. The example closes the report at 700 and reviews it at 950. Keep one reporting currency per packet. Scope each event ID to its producer source. orders has occurrence, first receipt, freeze and original value. changes has the parent ID, consecutive version starting at one, effective and known times. Replace requires a nonnegative full value. Retract requires a blank value and ends the chain. Versions follow nondecreasing effective time. A missing predecessor, unsupported receipt or revision before the order withholds the aggregate.

## Worked example

A moves from 10,000 to 9,000 before close, then to 7,500 after close. The correction is −1,500 minor units. B is retracted. D is restated to zero and still counts as one conversion.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
