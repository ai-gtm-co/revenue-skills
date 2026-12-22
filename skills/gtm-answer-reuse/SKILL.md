---
name: gtm-answer-reuse
description: "Decide when to reuse, recite, reparse or rewrite a saved answer after a playbook, reader, approved question, parser version or reviewed citation changes."
---

# Answer reuse and invalidation

Compare the prior answer record with the current evidence request. The reader, purpose, workspace, work and question meaning must match. A new edition or body requires rebuilding. A parser change requires a new extraction even for identical bytes.

Refresh the citation if the span changed or the review is too old. Pass a reuse candidate through current reader, edition and quote checks. Never return a cached answer directly from this review.

## What changed since the earlier answer was checked?

Confirm the current edition, authorized audience, reviewed question and exact anchor before considering reuse. Never use a match as permission to retrieve, cite or send a saved answer.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by sales enablement. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-edition-selection`.
