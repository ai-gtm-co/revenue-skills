---
name: gtm-rate-vintage
description: "Reconstruct forecast currency translation from an archived rate feed. Check effectivity, posting delay, age, rounding and quoted direction before comparing opportunity values across markets."
---

# Exchange rates at forecast close

Obtain the reporting currency, a dated rate book and a local-currency amount for each frozen CRM version. Select the most recent observation known at close. A newer publication or a repeat fetch cannot repair an old meeting snapshot.

Report converted amounts separately from missing and stale quotes. Never sum source currencies. Preserve the ratio direction and the exact rounding step.

## Which amounts have a current, reproducible rate at the freeze?

Verify the archived rate, its direction and first publication minute with the reporting owner before aggregating. The calculation is an offline reconciliation. Keep the original rate book and reporting currency fixed.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Finance systems. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-forecast-inclusion`.
