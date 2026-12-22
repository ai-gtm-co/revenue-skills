# Revenue partition health inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Each cut has one business date, a source count, a load count, the number of distinct non-null IDs and the number of null-key rows. Reference rows are keyed by cut and prior day. Use only earlier verified same-weekday counts. Flag absolute distance from the median strictly over the larger of `min_rows` and `deviations` times the unscaled median absolute deviation. This screen supplies no probability. The minimum row allowance prevents a flat history from making every difference fail.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

The three cuts total 300 source and 300 loaded rows. D3 is short by 25. D4 is high by 25 with one null and 25 duplicate rows. Both fail their historical screen even though the month balances.
