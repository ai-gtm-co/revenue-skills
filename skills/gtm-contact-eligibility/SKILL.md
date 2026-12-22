---
name: gtm-contact-eligibility
description: "Check contact preference records before an internal outreach review. Match contact, purpose, channel, expiry and active suppression. This is an evidence check only."
---

# Contact preference review

Which proposed contacts lack a current, purpose-specific basis for review?

Work from pseudonymous request and preference IDs. Match purpose and channel exactly. Treat any active global block, hard bounce or scoped denial as controlling. Do not infer consent from engagement or a delivered email.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

List blocked requests by reason and the evidence to verify. Omit personal contact details. A clear result means the supplied records agree. It establishes neither legal compliance nor permission to send.

Check the controlling source and obtain an independent permission review before any action. The owner is the preference data steward. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Would a later generic preference wrongly reopen a purpose-specific block?

Have the data steward verify the channel, purpose and effective withdrawal. Check each conflicting observation separately. Retain an explicit restriction until the responsible source resolves it.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-lifecycle-journey`.
