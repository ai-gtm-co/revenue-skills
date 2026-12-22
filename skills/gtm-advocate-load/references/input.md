# Advocate contact capacity inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use advocates for opaque customer IDs, maximum requests, explicit opt-outs and an optional inclusive pause date. verified means the contact history is complete across channels. Each contacts row represents one distinct invitation at its initial request date, with its latest known state. A completed or declined invitation still consumed attention. A declined invitation is separate from a standing opt-out.

The rolling interval includes the review date and the preceding window_days minus one dates. Include all unresolved requests from earlier windows. Future contacts cannot be counted as history.

## Worked example

B used one of two requests. C has no recent use because its contact is exactly 30 days old. F has an unanswered invitation older than the window. It still blocks another request.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
