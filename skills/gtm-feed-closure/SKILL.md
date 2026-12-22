---
name: gtm-feed-closure
description: "Decide whether a reporting partition has passed its event-time watermark across orders, receipts and service metrics. Use when a recent refresh can hide an incomplete feed."
---

# Operating feed closure

Use independent completeness attestations by hub and feed. A watermark identifies the event-time boundary covered by the source. A recent poll or a high row count cannot replace that statement.

Inspect the slowest feed and time since the last verified audit. Keep a partition pending until both event coverage and the configured safety interval have been met.

## Have all required feeds covered the reporting window?

Ask the warehouse owner for dated coverage through the required boundary from every affected source. Do not mark partitions complete, run backfills or promote an incomplete result.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Warehouse operations. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-shipment-grain`.
