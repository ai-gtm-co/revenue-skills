---
name: gtm-sequence-health
description: "Review outbound cadence exports for duplicate sends, contact pressure, hard bounces, complaints and missing delivery outcomes. Use before evaluating sequence performance."
---

# Outbound sequence health

Which sequences have enough clean delivery evidence for a review?

Use one row per attempted message and stable person IDs across sequences. Distinguish provider events from unique messages. Count every other included sequence when checking the contact cap. Never use opens as a proxy for positive replies.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Show final and pending counts, unique people over the cap, and rates with their denominators. Call out all sequences sharing an over-contacted person. Keep missing outcomes out of rates.

Reconcile pending outcomes and review shared suppression and cadence limits before continuing. The owner is sales development operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Is the same recipient being enrolled by two separate teams?

Union the applicable campaign histories under one recipient key. Inspect the first contact that crosses the cap. Suppressions and channel preferences remain binding even when a sequence has spare capacity.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-lifecycle-journey`.
