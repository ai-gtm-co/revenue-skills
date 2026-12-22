# Customer outcome comparability inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

One row in outcomes represents an advocate, story and edition. Supply two disjoint observation windows that close by the review date. Use elapsed seconds of work and positive completed tasks in each period. Enter explicit method, cohort and task identifiers for both. verified means a reviewer checked coverage of the eligible task populations.

The minimum task count applies to both periods. Positive gap_s indicates fewer seconds than the earlier rate at the later volume. Use the unrounded rate for the calculation. Only final displayed seconds are rounded. Compare saving_bps with the earlier effort per task. A zero earlier time has no relative saving.

## Worked example

A goes from 6000 seconds for 100 tasks to 9600 seconds for 200. Total time grows, yet effort per task falls from 60 to 48 seconds. At the later volume the gap is 2400 seconds. E changed measurement method, so its savings are withheld.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
