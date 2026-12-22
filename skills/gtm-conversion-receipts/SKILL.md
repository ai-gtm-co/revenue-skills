---
name: gtm-conversion-receipts
description: "Investigate duplicate ecommerce or offline conversion deliveries. Group retries under their producer and original event ID, and quarantine disagreements before rolling up campaign value."
---

# Conversion event deduplication

Ask for a list of expected conversions plus a separate delivery register. Compare source, event, order, time and value. Preserve the earliest visible receipt. A later change belongs in a revision ledger.

Keep identical event strings from different sources separate. Quarantine an identity collision instead of accepting whichever payload arrived last.

## Which callbacks describe the same economic event?

Check disputed delivery fields against the producer record and keep the original source and event pair intact. Do not replay callbacks or change platform conversion totals.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Marketing data engineering. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-touch-window`.
