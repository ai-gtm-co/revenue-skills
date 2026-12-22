---
name: gtm-sync-replay
description: "Dry-run a change-data-capture stream from a known cursor. Detect version gaps, conflicting retries and updates that revive deleted CRM records."
---

# CRM sync replay

Can the consumer advance its checkpoint without losing or resurrecting a record?

Freeze the partition, starting cursor and complete state at that cursor. Use a separate delivery ID for each retry. Compare source sequence, entity, operation, version and payload fingerprint. Never apply a suffix after an unresolved event.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Give the last safe preview cursor, first blocking sequence, duplicates and live versus deleted counts. Withhold the suffix and keep the source checkpoint unchanged. This is a read-only dry run.

Recover the earliest missing or conflicting source position and replay from the original checkpoint. The owner is integration engineering. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Which offset can be replayed without reviving a deleted record?

Verify contiguous positions, payload equality and the destination tombstone. Restart from the last complete record. A later receipt cannot close a missing earlier offset.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-event-delivery`.
