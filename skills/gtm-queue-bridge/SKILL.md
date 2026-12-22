---
name: gtm-queue-bridge
description: "Review a weekly operating improvement claim when a KPI changes from priority jobs to all obligations or switches back. Compare both populations and withhold rates across a basis change."
---

# Weekly queue definition bridge

Get a paired count for both periods under both definitions. Use the current definition to rebuild the previous count. Separate the movement on that common basis from the mechanical change of definition.

Show a rate only for an unchanged definition and positive starting count. Never infer economic benefit from a different denominator, a missing week or an empty starting population.

## How much of the apparent change comes from the counting rule?

Check both historical counts with the metric owner and confirm which obligations the weekly display included. Do not publish a benefit or percentage change when the basis changes or the starting count is zero.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Service analytics. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-feed-closure`.
