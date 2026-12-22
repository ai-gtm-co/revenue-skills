---
name: gtm-data-quality
description: "Profile an account export before CRM migration or routing. Find incomplete keys, stale rows, duplicate identities, invalid owner coverage and missing segment mappings. Prioritize distinct accounts by exposure."
---

# CRM data quality

Inspect connected identity groups before quoting exposure. Count each source row once. Trace any change in the owner totals, keeping an absent row separate from a repaired duplicate.

With the full repository, run `python -I -B -S workflows/operate.py data-quality --demo --memo` at its root. Keep the complete local JSON with `--out` at a fresh private path. The standalone workflow below uses just this unit.

Start with the data steward's account population and the current sales roster. Agree how old a record can be before it needs confirmation.

Return the rate for each check, the count of affected accounts, and exposure counted once per account. Sort the work by repair rank. Resolve duplicate clusters before editing ownership or segment. Distinguish stale data from future observations. Preserve restrictions and unknown permissions throughout.

Hand back the affected IDs with the primary repair and all secondary defects. Re-profile a fresh export. If coverage fails, withhold rates and isolate the extraction fault first.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Who appears in several defect counts but only once in the repair queue?

Confirm the match key with its source steward, then inspect owner coverage and age for every group member. Weighted exposure still describes source rows until the master identity is confirmed.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-crm-migration`.
