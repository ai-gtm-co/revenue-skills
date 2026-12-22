---
name: gtm-claim-math
description: "Check percentage lift, relative decline and percentage point claims before reusing a benchmark in a campaign, landing page or sales presentation."
---

# Claim arithmetic and denominators

Rebuild the two rates from event counts and eligible populations. Cross-multiply before rounding. For a difference in percentage points, subtract the rates. For relative change, divide the difference by the earlier rate. Retain the sign and identify a zero baseline.

Keep sample size and comparability visible. Show a small or changed sample as descriptive only. Do not convert it into a performance promise.

## Does the headline describe the change in the measured rate?

Reconcile the unit, comparison periods, cohort and denominators with the analyst who owns the query. Keep descriptive differences separate from causal effects and guarantees.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by marketing analytics. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-localization-parity`.
