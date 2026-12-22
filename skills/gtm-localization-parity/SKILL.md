---
name: gtm-localization-parity
description: "Review translated product claims for stale editions, changed numeric units, dropped pilot warnings and expanded audience scope before handing them to channel owners."
---

# Localized claim parity

Get the controlled claim record and the translator’s independent readback. Compare the literal unit, sign and magnitude alongside audience and availability. Keep one trace per localized asset so that a single incorrect translation can be isolated.

Only use language review confirmation for the stated edition. A structural match cannot establish fluency, cultural fit or whether the surrounding sentence preserves the meaning.

## Which localized copies still carry the approved qualifiers?

Send only mismatched fields to a fluent reviewer and request a dated revision-specific readback. Never infer translation fidelity or market permission from matching tokens.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by localization operations. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-content-lineage`.
