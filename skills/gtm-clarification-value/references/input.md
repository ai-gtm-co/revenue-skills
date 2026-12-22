# Clarification value under silence inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

Each case is independent. Use strictly positive integer weights for all three branches or null for all three. Partial weights require review. The strict threshold is (immediate minus silent net) divided by (yes net minus silent net). A null denominator gives no threshold. A threshold of one or higher cannot be beaten. Rates are hypothetical.

Require an unrounded strict mean improvement and a floor at least the supplied minimum. Round the displayed mean only after comparing exact integers. Ties keep the immediate choice. No assumed weights means no paid question. If even the best guarantee falls short, mark the minimum unreachable. Deadlines are exclusive and fees are charged once.

## Worked example

Q6 has a $1,100 immediate choice and a $50 fee. At 2:1:1 the proposed question averages $1,300, with $1,050 on silence. The yes share must exceed 1/10. At Q10 the identical fee and weights produce a −$50 floor and $750 mean. QU stays unweighted. QT sets the yes share exactly at 1/10. QF protects the full $1,100. Both retain the fallback.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
