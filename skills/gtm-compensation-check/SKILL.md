---
name: gtm-compensation-check
description: "Recompute a synthetic commission statement from approved credits, quota thresholds, marginal rates and reversals. Use to inspect differences before a compensation review."
---

# Commission statement review

What should an already approved credit schedule produce under this plan?

Confirm one plan period, crediting basis and currency. Reconcile eligible credits before payout math. Apply the accelerator only to the portion above quota. Treat a reversal as a correction to its referenced credit and recompute the full period.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Show credit, amount above quota, modeled payout, statement payout and signed difference per payee. Preserve the exact rounding convention. Treat a mismatch as a review request. This is a model and has no payroll authority.

Trace the disputed credit and plan revision to the approved statement before any payroll decision. The owner is compensation operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Does a late reversal change the marginal accelerator tier?

Reconstruct attainment in posting order and replay the reversal under the original plan terms. A net-zero statement can still pay two representatives incorrectly.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-partner-credit`.
