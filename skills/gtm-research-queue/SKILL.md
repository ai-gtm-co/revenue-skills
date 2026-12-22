---
name: gtm-research-queue
description: "Prioritize a queue of account research tasks under an analyst time limit. Compare review points, task minutes and capacity displaced while keeping restricted work out."
---

# Research time allocation

Agree on a common scoring rubric and one review window. Cost each investigation as an indivisible task. Remove restricted work and hold any eligible row without an estimate.

Compare feasible sets by total points, then prefer fewer minutes and a stable ID order. Explain which opportunities still lack capacity. Treat this as a review queue only.

## Which combination fits the research block?

Get the remaining effort estimates, confirm the point rubric and compare the displaced tasks. Queue priority is a planning assumption and never authorizes outreach.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by sales research lead. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-site-resolution`.
