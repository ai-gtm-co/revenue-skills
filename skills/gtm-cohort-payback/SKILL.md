---
name: gtm-cohort-payback
description: "Evaluate observed CAC payback by acquisition cohort, identify temporary crossings reversed by refunds and retain immature cohorts without extrapolation. Use to compare payback at the same cohort age."
---

# Acquisition payback cohorts

Group by acquisition vintage and cost basis. Retain all original customers, including churned customers with an explicit zero month. Use closed months only. Reconcile refunds in the month they hit, even when larger than that month's receipts.

Calculate the first crossing and the first month after which the observed balance stays nonnegative. Compare cohorts at one common age. A negative balance at the final observation is an open payback window, not a forecast of permanent loss.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Was crossing payback a durable result in the observed window?

Reconcile each original age, including later refunds and explicit zero periods. An apparent crossing says nothing about unobserved future reversals.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-recurring-bridge`.
