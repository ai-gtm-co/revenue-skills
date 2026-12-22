---
name: gtm-feature-scope
description: "Review audience claims about product availability against a local release register. Use for plan gates, regional pilots, rollout percentages and paused or scheduled releases."
---

# Feature rollout eligibility

Start with a single product claim and a specific audience. Test the plan and market together before comparing the supplied stable rollout bucket with the effective percentage. Keep a pilot distinct from general availability.

Report the reason a reader falls outside the release, the reviewed audience and the effective share. A cohort bucket predicts eligibility under one supplied rule. It cannot establish whether a person has tried the product.

## Who can actually use this feature at the decision date?

Ask the release owner to confirm the dated rule, rollout key and covered audience. Keep every market and plan qualifier in downstream copy. A positive bucket result never authorizes a general launch.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by product operations. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-claim-math`.
