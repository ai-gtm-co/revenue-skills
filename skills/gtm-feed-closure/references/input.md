# Operating feed closure inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Minutes are UTC offsets from midnight six dates before as_of. Close the operating window just before close_min. Use only receipts known by cut_min, inclusive. lanes supplies the hub list. feeds must contain exactly one orders, cash and queue row per lane. through_min is the exclusive upper bound of complete event coverage. checked_min is the last verified inspection. Require coverage through close plus buffer_min and age strictly below ttl_min. A feed known after cut_min remains pending. A coverage boundary beyond the inspection is invalid.

## Worked example

At 960 a feed can have been inspected at 958 and still cover only through 899. F remains pending. At D the watermark reaches 900 exactly. An extra minute of required coverage delays D.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
