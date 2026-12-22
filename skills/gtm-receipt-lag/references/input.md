# Inbound receipt lag inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use integer UTC minutes from midnight six days before as_of. The seven-day window ends at minute 10080, exclusive. Keep one timezone and the same cut_min across the four reviews. Each row in requests has a stable site and a submitted minute. Every receipts row points to one request, contains its first recorded receipt minute for that attempt and identifies accepted versus rejected deliveries. Missing accepted receipts mean unseen at this cut. The flag verified refers to original timestamp evidence. The lag ceiling is inclusive.

## Worked example

A was submitted at 525. A verified receipt at 542 shows a 17-minute capture delay even after the 575 retry. F first appears at 601. At 600 it stays out of the visible queue.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
