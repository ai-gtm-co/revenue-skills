---
name: gtm-demo-fit
description: "Check whether a named demo route can finish in a qualified specialist’s window. Use when a free calendar slot may still fail a skill, territory or customer deadline. Leave assignment across eligible routes to specialist matching."
---

# Technical demo eligibility

Choose one origin for the customer and specialist clocks. Split the rota at breaks and existing appointments. Use the approved service region and required skill for this request.

Start at the later of readiness and shift opening. Check the entire uninterrupted duration against both closing times. Give the scheduler the feasible routes and the binding limit on each rejected route.

## Why can a free slot miss the customer deadline?

Confirm the required skill, routing region and first uninterrupted start with the rota owner. An eligible window does not reserve the specialist.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to presales operations with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-specialist-matching`.
