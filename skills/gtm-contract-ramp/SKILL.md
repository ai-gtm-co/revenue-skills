---
name: gtm-contract-ramp
description: "Reconcile the base recurring charge for a billing period with dated contract ramps, a partial first month or an upgrade. Detect missing and overlapping effective rates and offsetting invoice differences per subscription."
---

# Contract ramp and proration

Ask for a single completed billing period and one contracted recurring component per subscription. Confirm calendar-day proration and a common billing currency. Separate usage, tax, service credits and settlement first. Keep the actual effective date of a change.

Intersect eligible service dates with the period. Require exactly one approved rate on each covered day. Sum the unrounded shares before rounding the subscription once. Reconcile each invoice before considering any net difference.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Did a mid-month upgrade transfer revenue between accounts?

Match the effective date, approved period price and service dates to the invoiced subscription. Never treat an unpriced interval as free service.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-service-credits`.
