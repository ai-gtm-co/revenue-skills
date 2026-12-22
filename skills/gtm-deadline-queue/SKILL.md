---
name: gtm-deadline-queue
description: "Choose internal response reviews when a shared desk has limited staffed minutes and different lead deadlines. Use for weighted triage where a simple highest-score-first sort can miss several promises."
---

# Response review scheduling

Request the remaining staffed minutes, effort and approved priority points for each request. Hold missing effort. Compute one serial plan with all eligible work ready now. Compare the selected order with what the team could actually staff.

The connected review recomputes the schedule after checking receipt, business time, assignment and suppression. Return the displaced work as well as the proposed order.

## Which reviews fit before their respective deadlines?

Confirm effort and suppression with the queue owner and compare the first displaced request before scheduling. Treat the schedule as internal preparation only. Never contact leads or reassign owners.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Inbound team lead. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-receipt-lag`.
