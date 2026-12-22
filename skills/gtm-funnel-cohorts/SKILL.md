---
name: gtm-funnel-cohorts
description: "Calculate lead-to-opportunity conversion by first qualification cohort using a fixed follow-up window. Use when recycled leads, duplicates or immature entries distort stage rates."
---

# Funnel conversion by entry cohort

Did conversion change after holding the entry event and follow-up window fixed?

Use a stable journey ID and the first qualifying event for that journey. Define the horizon before comparing periods. Re-entry into qualification keeps the original clock. A conversion predating qualification needs a history check.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Report unique entrants, mature entrants, qualified repeats and conversion by first-entry month. Withhold a rate when the event order is disputed. Show incomplete follow-up separately.

Reconstruct disputed event order from source history and compare equal follow-up periods. The owner is funnel analytics. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Would the conversion trend reverse if recycled leads kept their original entry month?

Reconcile first qualification and first downstream conversion on stable journey IDs. Inspect anomalous event order. A return to the same stage does not start a fresh denominator.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-spend-efficiency`.
