---
name: gtm-product-activation
description: "Measure product-led activation from trial starts and ordered product events. Use to separate trials still in their observation window from mature non-activation."
---

# Trial activation review

Did each trial reach a meaningful outcome within its observation window?

Define an account-level setup event and the first value event that must follow. Use a stable account key and ordered UTC minute offsets from one shared origin. Keep trials without full exposure outside the mature rate.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Report mature activated trials over mature starts, early evidence separately, and out-of-order cases by trial. Do not call a pending start a failed trial.

Verify missing setup events with the instrumentation owner before interpreting activation. The owner is product growth analytics. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Which apparent activations rely on out-of-order or repeated milestones?

Obtain the event chronology for a disputed trial and distinguish early activity from mature eligibility. Do not report immature customers as failed trials.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-expansion-signals`.
