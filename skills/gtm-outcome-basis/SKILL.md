---
name: gtm-outcome-basis
description: "Check customer case study outcomes, time saved, before and after comparisons and workload changes. Use when a story quotes total effort while volume, cohort or process has changed."
---

# Customer outcome comparability

Use completed tasks in both periods and observed seconds across the same population. Compare effort per task, then apply the earlier rate to the later volume. Subtract actual effort from that scenario to describe the volume-adjusted gap.

Keep unfavorable results visible. Withhold normalized estimates when task definitions, cohorts, measurement methods or evidence fail. Never multiply a short observation into an annual guarantee.

## Does the customer story compare like with like?

Have the analyst verify both cohorts, units, completed tasks and the method used in each period. The gap is a descriptive comparison. It cannot prove causality, released headcount or cash savings.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by customer analytics. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-reference-fit`.
