---
name: gtm-metric-contract
description: "Restate a dashboard rate under old and new rules using the same population at two cuts. Use to quantify denominator changes, composition shifts and definition breaks."
---

# Metric definition bridge

How much of the reported change survives a fixed definition?

Freeze the reporting grain and metric owner’s two rule versions. Evaluate eligibility and success under each definition for the full population of each period. Preserve explicit exclusions and require one row per unit per period. Do not compare a revised dashboard to an old baseline without restatement.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Show four rates with their numerators and denominators. Split the headline movement into performance under the current rule and the restated prior effect. Include the alternative ordering and interaction. A zero denominator leaves the comparison undefined.

Reconcile both denominators with the reporting owner and record when each definition changed. The owner is the metric steward. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## How much of the headline movement came from redefining the metric?

Recompute the old and new period under both definitions. Preserve their four numerators and denominators. Keep interaction effects separate from operating changes.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-incrementality`.
