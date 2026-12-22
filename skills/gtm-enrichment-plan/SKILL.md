---
name: gtm-enrichment-plan
description: "Plan a lead enrichment waterfall offline. Compare two provider orders against historical outcomes, field freshness, suppression and a fixed credit cap. Expose duplicates and missing provider evidence."
---

# Enrichment budget planner

Confirm one target field, one account universe, a freshness horizon and a shared credit unit. Use only historical results from approved exports. Remove ineligible rows from both plans. Freeze ordering before inspecting the result.

Compare newly verified accounts and total credits. Separate existing fresh coverage, skipped accounts, misses, unavailable evidence and budget exhaustion. Inspect the incremental contribution of each provider. An order that spends less but reaches fewer priority accounts may be worse.

Keep unknown outcomes unknown. A replay can guide a proposed experiment. It cannot place lookups, predict current pricing or grant contact permission.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Which account consumed the final credit without producing a usable result?

Inspect the first skipped provider, compare recorded alternatives and bound the value of another lookup. Provider misses remain misses. An absent historical result is unknown.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-data-quality`.
