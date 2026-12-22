---
name: gtm-retention-portfolio
description: "Allocate a capped budget and limited review slots across renewal offers exposed to two common demand scenarios. Use to compare the highest modeled mean with the strongest portfolio downside and isolate the cost of protecting it."
---

# Retention portfolio stress test

Agree on two common states of the world and one weight for the whole renewal cohort. Use contribution under no offer and under each offer scenario. Keep the full face value of each concession inside the budget, even when acceptance is uncertain.

Read both candidate portfolios. Compare whose offer moves, what the weaker scenario gains and what modeled mean is given up. Averaging each account’s worst case can miss how accounts offset one another.

## What does protecting the weaker demand scenario cost?

Verify the common scenario definitions, funded concession ceiling and available review slots. This protects only the two stated assumptions. It grants no discount or guarantee of realized retention.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to retention lead with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-renewal-exposure`.
