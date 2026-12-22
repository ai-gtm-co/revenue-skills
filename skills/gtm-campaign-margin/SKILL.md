---
name: gtm-campaign-margin
description: "Compare contribution per assigned user and campaign spend against an original holdout. Allow unequal arm sizes, returns, fulfillment costs and missing gross outcomes. Find the break-even spend range without claiming causal ROAS."
---

# Holdout contribution bounds

Agree on the same maturity horizon, currency and cost definition for both arms. Start with all assigned people, including people with a confirmed zero outcome. Set defensible lower and upper limits per unobserved person before examining the result.

Compute contribution after returns and fulfillment. Apply the control mean to the treatment population and subtract the campaign cost once. Report the full range and whether the sign could change. Require an independent design and exposure check before interpreting any difference.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Could an unobserved control outcome erase the apparent profit?

Check final returns, delivery costs and the missing-person bounds against the original assignments. The range describes missing evidence. It is not a statistical confidence interval.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-holdout-integrity`.
