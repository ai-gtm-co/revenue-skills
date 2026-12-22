---
name: gtm-campaign-portfolio
description: "Select a small set of complete campaign packages under one spend ceiling and placement conflicts. Use to compare a manual plan with the complete feasible set and find the next budget threshold for higher modeled net contribution."
---

# Campaign package allocation

Enter one indivisible package per row. Use net-of-fulfillment contribution before package spend, measured against a common no-campaign baseline. Keep mutually exclusive packages in one lane. Include all costs still avoidable at the cut.

Check the proposed portfolio against every feasible subset including doing nothing. Compare the cost of forcing each package and the least extra budget that opens a strictly better combination. Check audience pressure separately.

## What is the next spend ceiling that would actually improve the plan?

Confirm the package economics, common baseline and shared spend ceiling before comparing plans. These scenarios do not estimate causal lift or authorize an ad buy.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to growth finance with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-audience-pressure`.
