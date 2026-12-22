---
name: gtm-lead-response
description: "Audit speed to lead from arrival, staffed windows and human replies. Use when autoresponders, closures or missing responses distort a response-time SLA."
---

# Lead response clock

How long did the lead actually wait while its desk was staffed?

Confirm one clock origin and the staffed windows for each queue. Include holidays and shift gaps in the calendar. Count the first verified human response. Keep unanswered leads open and label their time as censored.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Separate answered breaches, overdue unanswered leads and open time remaining. Report the oldest staffed wait. Do not average open waits into a completed-response statistic.

Match the oldest overdue lead to its shift owner and verify the first human reply. The owner is inbound operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Did a staffing gap or an automated acknowledgement distort response time?

Request the staffed calendar and the first qualifying human response. Trace an arrival near the shift boundary. Distinguish still-open delays from replies that were eventually late.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-assignment-handoff`.
