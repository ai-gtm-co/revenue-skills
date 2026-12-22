# Weekly queue definition bridge inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Minutes are UTC offsets from midnight six dates before as_of. Close the operating window just before close_min. Use only receipts known by cut_min, inclusive. weeks holds the two counting rules and parallel primary and all-job counts for each period. Primary must be a subset of all obligations. Headline equals current displayed minus earlier displayed. The basis effect equals the prior count under the current definition minus the prior display. Same-basis movement plus the effect must equal the headline. Positive improvement_bps means a smaller queue.

## Worked example

A previously showed one primary job out of two total. Now it shows one total. The headline is flat. Under the current definition the queue shrank by one, while the definition added one to the display. The rate is withheld.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
