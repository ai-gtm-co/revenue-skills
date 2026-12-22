---
name: gtm-flight-window
description: "Check that a proposed fixed campaign spend fits the remaining flight under a daily cap, lead time and channel blackout dates. Use before comparing alternative placements or revising a launch calendar."
---

# Campaign flight feasibility

Use one market calendar. Enter remaining spend only. Include known shutdowns and the lead time that still applies at this cutoff. Inspect the first available date, count of usable days and unplaceable amount.

Check a shortfall against the channel owner’s calendar before moving budget. An extension may invalidate the creative approval or the audience extract.

## Can the channel absorb the planned spend before the flight ends?

Check the end date, remaining spend and applicable closures with the media owner. A feasible pacing envelope authorizes no spend.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to campaign operations with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-creative-clearance`.
