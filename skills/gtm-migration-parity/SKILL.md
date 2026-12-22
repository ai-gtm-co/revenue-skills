---
name: gtm-migration-parity
description: "Reconcile a staged CRM migration with an independent destination export before cutover. Detect swapped values, unexpected records, changed permissions and revision drift even when control totals match."
---

# Migration readback

Get the approved after-images and a fresh, independently exported destination cut with the same key scope. Prove the population on both sides before reading totals.

Reconcile by destination ID and inspect the changed fields. Separate missing, extra and changed rows, and bring any permission expansion to the privacy owner first. Report net difference and absolute difference side by side. A zero aggregate can hide two errors.

Return the revision for each conflict. Re-export after any edit. Never issue a live correction, reverse an unknown revision or conclude that the cutover is authorized.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Would the cutover still look correct if two accounts swapped equal amounts?

Trace every changed target field and escalate broader preferences even when the amount is unchanged. A net balance of zero is insufficient evidence of parity.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-identity-review`.
