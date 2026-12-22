# Claim arithmetic and denominators inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

In measures, record the same claim, revision and audience as the rollout register. A success belongs to its own positive base. The reported magnitude is nonnegative and measured in hundredths. Direction carries the sign. Use points for a difference in rates or relative for a change divided by the earlier rate. Fractions truncate toward zero after the final calculation.

The floor applies separately to each population. A reviewer supplies comparable after checking time windows, definition, audience and attribution. The floor is a reporting policy, never a significance test.

## Worked example

A moves from 20/100 to 25/100. That is 500 hundredths of a percentage point, or a relative rise of 2500 hundredths of a percent. The first draft combines 500 with the relative label. D meets the arithmetic rule with a smaller base.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
