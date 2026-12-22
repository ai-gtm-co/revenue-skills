---
name: gtm-stage-integrity
description: "Inspect open CRM opportunities for missing stage evidence, excessive stage age and absent next steps. Use for pipeline hygiene before a forecast review."
---

# Opportunity stage evidence

Which open deals have enough current evidence to stay in their reported stage?

Confirm the stage playbook version and one current stage entry per opportunity. Match evidence to that entry. A meeting before the current entry cannot satisfy the new review. Keep unresolved amount visible even when there are several exceptions.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

List amount held once per deal and group reasons independently. Quote the stage entry date, missing criterion and next-step date. A missing field is a request for evidence, never an automatic stage change.

Ask the opportunity owner to substantiate the current stage and its next dated event. The owner is sales operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Could the stage remain valid if its newest supporting event were revoked?

Review the exit criteria against dated source evidence and confirm the next customer commitment. A seller-edited label alone cannot establish progression.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-deal-momentum`.
