---
name: gtm-source-refresh
description: "Decide whether a saved account fact needs a new parse, a fresh source check or retirement. Use on a local history of full reads, validated unchanged responses, missing pages and timeouts."
---

# Research source refresh

Check the previous confirmation date and body identifier against the current read. A positive unchanged response has to refer to the same body. If the extraction rule changes, put the stored body through that new rule.

A timeout leaves the earlier confirmation date alone. Report it as an unresolved refresh. Distinguish a removed resource from a retracted business claim.

## Can an unchanged page support a new interpretation?

Recheck the same source and bind the observed content and rule to a new confirmation. A successful read does not verify the extracted claim.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by research operations. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-signal-lineage`.
