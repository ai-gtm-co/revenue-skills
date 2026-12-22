# Receipt and reversal reconciliation inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Minutes are UTC offsets from midnight six dates before as_of. Close the operating window just before close_min. Use only receipts known by cut_min, inclusive. balances contains one signed-off expected net and one native currency per hub. The packet header names the reporting context. The native currency on each line governs that lane. ledger holds positive minor amounts. A receipt has no parent. A reversal needs a distinct receipt ID, matching currency and lane, and cannot exceed its remaining balance. Effective time determines the period. The receipt must be visible by review.

## Worked example

A has 120,000 USD cents received and 10,000 reversed. B has 47,000 EUR cents received and 7,000 reversed. The two net amounts are 110,000 USD cents and 40,000 EUR cents. They stay separate throughout.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
