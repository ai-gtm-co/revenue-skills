---
name: gtm-content-lineage
description: "Find the impact of a source revision on localized pages, decks, emails and derivative assets. Use to plan corrections when an intermediate asset might be stale."
---

# Derivative content impact

Start with a complete list of roots, source revisions, immediate parents and channel assets. Follow each copy back to its origin. Require that every step belongs to the same claim and revision.

Separate an asset’s own lag from inherited lag. Give live copies priority, then inspect scheduled or draft derivatives. A child showing a current label can still descend from an outdated source.

## Which downstream assets need inspection after a revision?

Give live placements and their first outdated ancestor to each channel owner for inspection. Never rewrite or unpublish a derivative automatically.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by content operations. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-feature-scope`.
