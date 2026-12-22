---
name: gtm-payment-recovery
description: "Triage failed subscription payments using settled amounts, uncertain attempts, soft or hard declines, credit notes, retry windows and disputes. Distinguish an eligible manual review from authorization to charge."
---

# Payment recovery queue

Reconstruct the ordered attempts per invoice. Count only confirmed settlements as cash. Keep credit notes separate from cash. An unknown result anywhere in the chain requires lookup of that same attempt, even if a later retry appears successful.

Route disputes and hard declines away from automatic recovery. Apply the retry cap and cooldown to the recorded history. Show the outstanding amount for manual review and the balances that require lookup. This skill has no payment or messaging adapter.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Could another collection attempt double-charge the subscription?

Resolve every unknown attempt against its original key before considering the residual balance. A dispute or hard decline is a stop even when the invoice is overdue.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-collections-aging`.
