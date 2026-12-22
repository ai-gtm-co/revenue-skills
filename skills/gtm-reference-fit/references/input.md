# Buyer and reference matching inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use requests for up to eight buyer needs in one planning batch. Each stories row represents a single advocate with a single current story and language. Enter up to three candidates per request. Each request and advocate pair must occur once. A request with no candidates remains visible. For a named candidate, screened confirms the conflict review and conflict records its result.

Score from 0 to 100 within one reviewed rubric. Set the same floor for the entire batch. Each advocate can be proposed at most once in the batch, including across dates. Do not use an unrelated customer identifier as a score.

## Worked example

O1 prefers A by score but can also use B. O2 needs A after other constraints apply. Reserving A for O2 and assigning B to O1 covers both. Verify current permission, comparable results and remaining capacity separately.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
