# Deal momentum inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

`deals` contains current open opportunities. Supply stable account and opportunity IDs, amount, stage, opening date, current close date, next dated action or null, and the confirmed count of close date pushes. `events` must refer to these deals. Meetings and replies require a stable buyer `person` ID. Tasks and notes carry null. Never include message bodies.

The recent window includes the review day and the preceding `window_days` minus one days. The previous window has equal length. Evidence recorded after the cut is excluded. The clock cannot run backwards. Quiet requires a full recent window since opening, while cooling requires two full windows. Pushes at or above `push_limit` trigger review. A next step due today remains timely.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

P2 has a seller note and a reply recorded in December. Neither can replace November buyer evidence. P5 has only four days of history, so its silence is still immature. In the alternative a dated meeting, a current next step and a corrected push history resolve P2.
