---
name: gtm-recurring-bridge
description: "Bridge opening and closing monthly recurring revenue by customer. Separate new, reactivated, expanded, contracted and churned amounts and compute cohort GRR and NRR."
---

# Recurring revenue waterfall

What changed in the opening customer base, and what came from outside it?

Normalize to one monthly recurring basis and one currency before running. Aggregate products to a stable customer key. Require explicit observed zero balances. A missing snapshot value cannot be called churn. Separate reactivation from new acquisition using earlier history.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Show a signed waterfall and residual. Give the opening denominator and the retained amount before quoting GRR or NRR. Suppress portfolio rates for incomplete balances or uncertain history. This is a recurring-value comparison, independent of cash receipts.

Confirm the missing balance or customer history and rerun the complete opening cohort. The owner is revenue analytics. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Which customer changed the denominator when a subscription was rekeyed?

Trace opening recurring revenue to stable customer IDs. Separate churn, contraction, expansion and new revenue. Keep gross retention independent from expansion and new logos.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-renewal-calendar`.
