# Research time allocation inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

One jobs row describes an investigation, its account, estimated minutes, priority points and a research restriction. Supply a nonnegative budget in minutes. All scores must use the same scale. The exact bounded allocation can leave time idle. Each task can appear once. Restricted tasks never compete. If an unrestricted task lacks a duration, its effect on the optimum is unknown. The integrated workflow checks the account evidence before calling this allocator again.

## Worked example

A is missing its time estimate. Adding 20 minutes makes it comparable. D stays excluded. In the linked example B and E fit a 25-minute block. Increasing it to 30 favors A and E.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
