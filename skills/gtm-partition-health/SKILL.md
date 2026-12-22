---
name: gtm-partition-health
description: "Compare daily warehouse row counts to independent source totals and robust same-weekday baselines. Check null keys, duplicates, sparse reference history and offsetting partition errors before a dashboard refresh."
---

# Revenue partition health

Set the reporting timezone and row grain before slicing a table. Collect independent counts by business day. Compare with verified prior instances of the same weekday under the same definition. Exclude known maintenance or backfills from the reference and explain why.

Check missing IDs and duplicate excess separately. Matching counts can still reflect an upstream outage. Flag unusual volume for investigation and keep the source comparison distinct from the historical screen.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Does a balanced total hide a broken business day?

Reconcile each source partition and check the weekday history before scheduling any reload. A historical deviation can identify an investigation but cannot justify deleting records.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-late-arrivals`.
