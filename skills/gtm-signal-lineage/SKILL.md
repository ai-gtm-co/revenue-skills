---
name: gtm-signal-lineage
description: "Check whether multiple account signals corroborate the same event or repeat a syndicated source. Use when a news feed, partner note and company release may all describe one origin."
---

# Independent signal corroboration

Name one event per investigation. Bring the primary source and the collection and withdrawal dates for every report. Group copies by their original source before counting support.

Inspect all current contradictions before ranking. A single denial can require a review even when two more visible sources agree. Keep an unclear attribution out of the count.

## How many independent observations are behind these headlines?

Trace each current report back to its independent origin and review any denial before relying on the signal. Two independent observations do not imply permission, fit or purchase intent.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by account intelligence. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-research-queue`.
