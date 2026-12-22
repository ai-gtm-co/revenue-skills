---
name: gtm-crm-migration
description: "Stage a CRM account migration from two local extracts and a reviewed crosswalk. Use for rekeys, duplicate external IDs, stale writes, field changes, permission conflicts and rollback planning before cutover."
---

# CRM migration planner

Use a fresh target read to recheck the proposed version and owner. Where it differs from both the expected and proposed row, withhold that update. An identical proposal already present needs no second update.

With the full repository, run `python -I -B -S workflows/operate.py crm-migration --demo --memo` at its root. Keep the complete local JSON with `--out` at a fresh private path. The standalone workflow below uses just this unit.

1. Freeze the two cuts and the independently reviewed crosswalk. Require a stable external key and an exact destination ID for every source account. Ask who owns the owner-to-area roster.
2. Split the plan into CREATE, UPDATE, KEEP and QUARANTINE. Inspect the changed fields, current revision and destination for each proposed change. Escalate every member of a collision together.
3. Give the migration lead the quarantined value, the count of restrictions preserved and a rollback rehearsal. An undo is valid only against the exact proposed image. If anything changed after staging, obtain a new extract.
4. Compare a separate readback before switching traffic. Keep live mutation, deletion and outreach outside this review.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Can a proposed update be reversed after another editor changes the destination?

Match both images and the expected target revision. Compare retained restrictions before any cutover review. Keep a changed destination untouched and obtain a new extract.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-migration-parity`.
