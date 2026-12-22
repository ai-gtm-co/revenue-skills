---
name: gtm-quote-anchor
description: "Verify an exact sentence citation in a compact sales enablement note. Use for changed wording, repeated examples, character offsets, truncated qualifications and source digest checks."
---

# Exact quotation anchor

Obtain the content and reviewed sentence digests from an independent citation record. Check the entire UTF-8 body and then the half-open range in Unicode code points. Require a whole sentence with a unique occurrence in the supplied note.

Report only verification and position status. Review surrounding context separately. An intact quotation can still be inappropriate for the buyer or reader.

## Does the cited sentence still exist in exactly that edition?

Ask the editor to verify the sentence in context, its exact range and both independent digests. Use authorized material only. A digest verifies identity against the reviewed reference and grants no reading permission.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by knowledge operations. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-reader-access`.
