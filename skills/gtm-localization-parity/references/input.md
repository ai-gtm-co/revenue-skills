# Localized claim parity inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use one row in claims for each approved revision and one or more copies per claim. Each copy ID is a distinct asset. Enter locale as a stable language or market tag. The qualifier names the required treatment, including withhold. Use integer hundredths with the same direction and unit conventions as claim arithmetic.

The translator reads the rendered asset and supplies the seven structured fields independently. Set reviewed only after that comparison. A duplicate claim and locale can represent separate asset IDs.

## Worked example

The Spanish copy of A has the right number and audience but initially presents a pilot as a general release. Both localized copies need their own readback. C retains a withholding instruction.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
