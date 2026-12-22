---
name: gtm-segment-fit
description: "Rank accounts against an explicit ideal customer profile when missing firmographics, exclusions or stale observations could change the shortlist."
---

# Account fit review

Which accounts clear the fit threshold even if every unknown criterion fails?

Agree on observable criteria and weights before looking at named accounts. Mark mandatory criteria separately. Treat missing enrichment as unknown. Remove explicit exclusions from the shortlist regardless of score.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Give lower and upper scores, certain fits, clear exclusions and borderline accounts. Check unresolved mandatory criteria first. Within that priority, check the highest weight first and break ties by ID. Keep a fit assessment separate from outreach eligibility.

Verify mandatory gaps first, then the highest-weight unresolved attribute in the account record. The owner is the segment owner. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Would a prospect still qualify if the strongest optional signal vanished?

Ask for the missing mandatory attribute and recalculate the lower and upper fit bounds. Do not convert an unknown eligibility requirement into a positive match.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-signal-review`.
