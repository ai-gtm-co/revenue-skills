---
name: gtm-automation-payback
description: "Estimate workflow automation break-even from recurring volume, retained human review, rework, compute and fixed cost. Stress lower volume and withheld time savings. Use for a build versus keep decision before making an ROI claim."
---

# Automation break-even

Start with a single recurring population and two comparable ways of handling it. Ask what can genuinely be redeployed. Preserve the full burden of slower exceptions. Translate saved time into capacity value and deduct incremental compute, subscriptions and the one-time build.

Show both the planned and lower-volume case. Check recovery within the requested horizon. Keep unresolved work in scope and withhold payback if the paired inputs are incomplete. A capacity estimate is not a promise of cash savings.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Would the build still pay back at reduced volume?

Confirm repair time on slow exceptions, the realizable capacity and the full recurring charge. Reclaimed minutes can support another task without lowering payroll.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-rework-drivers`.
