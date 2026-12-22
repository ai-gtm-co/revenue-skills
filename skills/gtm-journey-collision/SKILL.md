---
name: gtm-journey-collision
description: "Evaluate simultaneous optional email and push steps for the same person. Reconcile channel permission, a global block, quiet hours, recent pressure and equally ranked journey triggers. Return a review shortlist with no sending."
---

# Cross-channel collision review

Select one decision instant. Count recent touches across the relevant channels and journeys, including activity performed outside this tool. Agree a shared rolling period before calculating the counts. Use the recipient's local time at that instant.

Resolve the global block first. Defer when pressure is high or it is quiet time. For two otherwise eligible steps at the same priority, hold both for a decision. No step is sent. Recheck permission, priority and current activity before a later review.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Which journey should wait when two triggers fire together?

Resolve the tied steps and missing preferences at the person level before reviewing any next action. An eligible time slot is not permission to send.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-contact-eligibility`.
