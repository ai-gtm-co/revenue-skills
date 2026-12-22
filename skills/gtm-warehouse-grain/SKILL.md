---
name: gtm-warehouse-grain
description: "Audit a temporal fact-to-dimension join before shipping a warehouse model. Reconcile natural keys, validity intervals, late records, duplicated revenue and unmatched amounts at a chosen cutoff."
---

# Warehouse grain audit

Inspect the join count per visible fact with the published as-of rule. Reconcile inflated and missing value separately. Withhold a refresh on an unmatched or duplicated row even when net totals match.

With the full repository, run `python -I -B -S workflows/operate.py warehouse-grain --demo --memo` at its root. Keep the complete local JSON with `--out` at a fresh private path. The standalone workflow below uses just this unit.

Confirm one row per booked transaction and one row per dimension version. Freeze the knowledge date. Join on the account key and the fact's effective date, using an exclusive upper bound.

Compare the source value, the naive inner join and the value with exactly one match. Identify missing and duplicated amounts independently. Return every candidate version on a disputed fact. Never choose the first match, drop duplicates or accept a matching grand total as proof.

Correct the source history and rebuild affected partitions. Preserve the earlier cut. Report records that were unavailable at that date separately from unmatched facts.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Can a missing account version offset a duplicate in the same aggregate?

Inspect the half-open intervals around the first affected booking. Rebuild at the original knowledge date. Resolve candidate ambiguity before crediting any territory.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-migration-parity`.
