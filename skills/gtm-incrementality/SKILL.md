---
name: gtm-incrementality
description: "Analyze a randomized marketing holdout or lifecycle experiment by original assignment. Check split drift, crossover, cohort maturity and unknown conversion labels. Separate experimental contrasts from campaign credit."
---

# Campaign holdout analysis

Ask how assignments were randomized and when the follow-up window closes. Start from every assigned subject, including no-shows and crossovers. Confirm a single outcome definition for both groups. Never move a noncompliant subject to the other arm.

Report assigned and converted counts, missing evidence, allocation drift and the range of possible conversion differences. Bound unknown outcomes both ways. Explain why this differs from redistributing credit across marketing touches.

The result is descriptive. A complete sample still needs an experimental design review and a separate uncertainty analysis before making a causal or spending decision. The allocation tolerance is a predeclared operational guardrail. It has no statistical significance interpretation.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Could unknown conversions change the sign of the observed difference?

Request a complete outcome window for both original randomized arms. Confirm crossover before interpreting the range. Attribution weights cannot serve as treatment assignments.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-pilot-pairs`.
