---
name: gtm-renewal-calendar
description: "Build an internal renewal queue from contract versions, term ends, notice days and owners. Use to identify missing amendments and overdue review deadlines."
---

# Renewal notice calendar

Which renewal needs an internal decision before its notice window closes?

Use the agreement owner’s reviewed term end and calendar-day convention. Identify the one effective revision by contract. Keep superseded documents for history. Escalate ambiguous dates and exceptional business-day terms to the contract owner.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Return notice day, days remaining, responsible owner and approaching value. Mark overdue items separately. A computed date is an operational reminder and cannot interpret a contract or issue a notice.

Confirm the operative amendment and notice convention with the agreement owner. The owner is renewal operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Did a superseding agreement change the notice deadline?

Find the effective revision and re-evaluate the notice date against the planning cut. Preserve the superseded date for audit. Never infer renewal consent from a missing cancellation record.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-renewal-triage`.
