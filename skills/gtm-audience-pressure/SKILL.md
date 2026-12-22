---
name: gtm-audience-pressure
description: "Measure audience overlap and remaining frequency headroom across proposed campaigns. Use to preserve holdouts, missing permission and a shared contact limit when two individually valid audiences overlap."
---

# Cross-campaign contact pressure

Choose one cap window and one stable audience key per person across channels. Count prior touches once at the person level. Enter proposed touches on the exact campaign membership with its current permission record. Keep control assignments intact.

Inspect individual exclusions before comparing packages. Report shared members separately from over-cap members. Splitting one contact into multiple IDs hides pressure.

## Are two separately eligible campaigns safe to combine?

Confirm membership permission, the remaining cap and the control assignment at the same cut. The proposal never opts anyone in, sends a message or removes an existing holdout.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to lifecycle operations with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-campaign-portfolio`.
