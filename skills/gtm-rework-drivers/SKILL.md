---
name: gtm-rework-drivers
description: "Rank recurring CRM, pipeline or operations defects by actual rework seconds. Reconcile ticket-level totals to repair events, retain open causes, separate reopened tickets from repeated exports and identify the first corrective action to investigate."
---

# Rework by root cause

Ask for a ticket register and the individual work events. Use one primary cause per event. A reopened ticket can legitimately have several events. The same event seen in two exports is one activity.

Inspect missing or unconfirmed activity before reporting a ranking. Prioritize causes by confirmed active time across complete tickets. State the excluded seconds and which issues need a new readback. A high share alone says nothing about the amount that can be prevented.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Which defect consumes the largest share of closed repair work?

Check the event identities, confirm each activity and resolve open tickets before sizing a fix. A repeated export does not establish repeated labor.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-effort-budget`.
