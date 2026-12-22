---
name: gtm-concession-policy
description: "Review recurring renewal concessions against a contract phase, authorized discount, price floor and post-discount margin. Use for renewal exceptions when an existing approval might refer to a previous term."
---

# Renewal price guardrails

Match one renewal term and its approval to the same account. Use annualized amounts for standard price, avoidable service cost, contractual minimum and recurring concession. Keep one-time credits separate.

Find the tightest feasible discount using the policy cap and both floors. Report remaining room only with a current approval for that phase. Escalate an impossible baseline instead of treating a zero concession as safe.

## Does the proposed concession satisfy every price condition at renewal?

Confirm the renewal phase, grant dates and minimum contribution with the deal desk. A passing scenario does not grant pricing authority or amend a contract.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to deal desk with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-renewal-uplift`.
