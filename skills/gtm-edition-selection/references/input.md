# Current playbook edition inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Enter one request per answer in requests. Include a complete history in editions, one row per work and edition name, and a unique positive sequence within each work. Issue sequences increase with authority. Scheduled editions and late knowledge are allowed. Enter an exclusive until date when applicable. Set status to withdrawn for a withdrawal record with its own effective and known dates.

Only the as-of register is in scope. confirmed records independent verification of the selected edition. A confirmed withdrawal is a valid decision to withhold. Each work needs a history even when nothing is yet effective.

## Worked example

For A, e1 predates e2. e3 takes effect next month. Until e2 is confirmed, no older answer can be reused. F has a confirmed withdrawal in e2 and retains no fallback.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
