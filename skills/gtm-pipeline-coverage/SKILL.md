---
name: gtm-pipeline-coverage
description: "Compute remaining pipeline coverage against a period bookings target, exclude late or unsupported deals and stress the loss of the largest opportunity."
---

# Pipeline coverage stress test

Would the open pipeline still cover the target without its largest eligible deal?

Start from booked value already reconciled to the quota period. Separate eligible open deals from stale or out-of-period amounts. Use the supplied coverage threshold and show the raw amount gap alongside any multiple.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Show remaining target, eligible open amount, coverage and the largest-deal downside by team. When bookings already cover the target, show the surplus and leave the coverage multiple undefined. Avoid describing a scenario as forecast probability.

Check the largest dependency and the close-date evidence with the team before changing the forecast. The owner is the forecasting lead. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## If the largest deal slipped one period, which team would still cover target?

Confirm in-period timing for the largest opportunity and compare remaining target with the stressed pool. Keep already-booked revenue out of open coverage.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-forecast-scenarios`.
