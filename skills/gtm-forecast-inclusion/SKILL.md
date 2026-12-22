---
name: gtm-forecast-inclusion
description: "Rebuild a forecast cohort for a half-open fiscal period. Separate won, lost, out-of-period and below-threshold opportunities from the weighted open pipeline."
---

# Forecast period inclusion

Request the approved fiscal calendar and the exact CRM versions for the meeting. Use the close date known at that time. Exclude the first day of the following period. Keep won revenue separate from probabilistic open amounts.

Inspect held stages and low-confidence opportunities before comparing totals. A stage threshold changes the included population, even if the source records are unchanged.

## Which frozen lines belong to the period under this forecast policy?

Ask sales operations to confirm the effective period and the frozen stage and probability for disputed lines. Do not update stage probabilities, opportunity dates or the forecast category.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Sales operations. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-hindsight-check`.
