---
name: gtm-forecast-scenarios
description: "Estimate period bookings by stage using mature equal-horizon cohorts. Use for scenario planning, quota gaps, incomplete outcomes, late reports, concentration risk and per-deal explanations."
---

# Forecast scenarios

Set the period, quota, minimum support and stress in basis points before looking at results. Use historical snapshots taken the same number of days before their own period end. Include open and unreported outcomes so missing winners cannot disappear.

Show booked, in-period open, pushed outside, and unresolved separately. Give each deal's stage denominator, known wins, missing labels and weighted contribution. Explain the forecast if the largest weighted deal slips. Report the range with the target gap. Withhold the portfolio point estimate if even one in-period stage has too little support.

Call out uncertainty due to missing evidence separately from the chosen rate shock. This is a planning scenario, never a confidence interval or a promise. Review late wins independently before restating.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Can the period still reach target if the largest weighted deal slips?

Disclose known wins and unknown outcomes at the same horizon for every relevant stage. A scenario bound has no confidence level. Report the observation cut with it.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-forecast-backtest`.
