---
name: gtm-hindsight-check
description: "Audit published pipeline or forecast lines against the as-of version, including apparently matching amounts supported by later edits. Separate provenance exceptions from rounding and value differences."
---

# Forecast hindsight review

Get the frozen export and the version listed in the published working file. Compare gross translated line amounts before applying any weighting. Test provenance independently from amount equality. A materiality tolerance applies only to value differences.

Report the signed variance and the sum of absolute differences. Offset errors can make the total look correct. Preserve the original record even if corrected history is now available.

## Can the published line be explained without later evidence?

Check the exact cited version and freeze receipt against the forecast workbook before explaining any variance. Withhold a reproducibility claim when the cited record cannot be established. Preserve the original forecast.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Revenue intelligence. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-crm-vintage`.
