---
name: gtm-late-arrivals
description: "Rebuild closed-period revenue by effective day and first recorded date. Resolve repeated events, preserve the original close, and find backfills missed by a short lookback even when late sales and refunds cancel."
---

# Late revenue restatement

Preserve the originally recorded sales and refunds for each business date. Rebuild them from the event log using only what was known at the close. Separately compute the restated amounts by the review cut. Inspect the gap to the loaded tables.

List unreconciled partitions older than the current incremental window. A new event for an old day needs a scoped repair. Retain the old close even when its restatement changes.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Can a zero net change still require a partition repair?

Inspect late sales and refunds by effective day and confirm the destination readback. A restatement must never replace the frozen close.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-backfill-budget`.
