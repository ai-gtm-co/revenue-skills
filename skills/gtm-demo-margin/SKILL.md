---
name: gtm-demo-margin
description: "Reconcile the contribution assigned to a technical demo route with dated commercial evidence and fully loaded specialist costs. Use to check the values behind competing meeting slots before allocating people."
---

# Presales contribution by route

Start from a conditional contribution for the same service scope before presales costs. Exclude specialist costs already included upstream. Record prep and delivery separately and use one loaded hourly rate.

Return the net contribution by route and the first unsupported price. Keep mutually exclusive routes separate. A highest single value can still make a poor assignment.

## What is one qualified demo worth after delivery cost?

Reconcile the price window and cost basis with finance before ranking this route. Do not add alternatives for one deal or present a scenario as booked revenue.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to sales finance with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-demo-fit`.
